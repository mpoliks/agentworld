"""awlab: run experiment cards, check the instrument, inspect runs."""

from __future__ import annotations

import functools
import http.server
import json
import statistics
import webbrowser
from pathlib import Path

import click

from agentworld_lab.card import load_card
from agentworld_lab.runlog import export_trace, write_batch
from agentworld_lab.runner import (
    BudgetError,
    build_runs,
    execute,
    make_backend,
    measures,
    out_dir_for,
)

LAB_DIR = Path(__file__).resolve().parent.parent
DEFAULT_RUNS = LAB_DIR / "runs"


@click.group()
def main() -> None:
    """Agentworld Lab."""


def _backends(card, runs, url_overrides):
    used = {getattr(p, "backend", None) for r in runs for p in r.policies.values()} - {None}
    out = {}
    for name in used:
        spec = card.backends[name]
        if name in url_overrides:
            spec = spec.model_copy(update={"base_url": url_overrides[name]})
        out[name] = make_backend(name, spec)
    return out


@main.command()
@click.argument("card_path", type=click.Path(exists=True, dir_okay=False))
@click.option("--population", "-p", multiple=True, help="Run only these populations.")
@click.option("--seeds", type=int, help="Override the card's seed count.")
@click.option("--max-usd", type=float, help="Spending cap; required above 0 for paid backends.")
@click.option("--url", multiple=True, help="Override a backend URL: NAME=URL.")
@click.option("--out", type=click.Path(file_okay=False), default=str(DEFAULT_RUNS))
def run(card_path, population, seeds, max_usd, url, out):
    """Run every population x seed of a card and write the logs."""
    card = load_card(card_path)
    runs = build_runs(card, list(population) or None, seeds)
    overrides = dict(u.split("=", 1) for u in url)
    backends = _backends(card, runs, overrides)
    cap = card.max_usd if max_usd is None else max_usd
    click.echo(f"{card.name}: {len(runs)} runs, backends {sorted(backends) or 'none'}, "
               f"cap ${cap:.2f}")
    try:
        execute(runs, backends, cap, progress=click.echo)
    except BudgetError as e:
        raise click.ClickException(str(e)) from e
    batch = write_batch(out_dir_for(Path(out), card), runs, backends, cap)
    _print_summary(runs)
    click.echo(f"wrote {batch}")


def _print_summary(runs) -> None:
    by_pop: dict[str, list] = {}
    for r in runs:
        by_pop.setdefault(r.population.name, []).append(measures(r))
    for pop, ms in by_pop.items():
        effs = [m["efficiency_mean"] for m in ms if m["efficiency_mean"] is not None]
        calls = sum(m["model_calls"] for m in ms)
        errs = sum(m["parse_errors"] + m["model_errors"] for m in ms)
        usd = sum(m["usd"] for m in ms)
        eff = f"{statistics.mean(effs):.3f}" if effs else "n/a"
        sd = f"{statistics.pstdev(effs):.3f}" if len(effs) > 1 else "-"
        click.echo(f"  {pop:24s} efficiency {eff} (sd {sd}, n={len(effs)})  "
                   f"model calls {calls}, errors {errs}, ${usd:.4f}")


@main.command("check-zi")
@click.option("--seeds", type=int, default=30)
def check_zi(seeds):
    """Instrument check: ZI-C must reach Gode-Sunder efficiency, above ZI-U."""
    card = load_card(LAB_DIR / "cards" / "instrument_zi.yaml")
    runs = execute(build_runs(card, seeds=seeds), {}, 0.0)
    effs: dict[str, list[float]] = {}
    for r in runs:
        effs.setdefault(r.population.name, []).append(measures(r)["efficiency_mean"])
    for pop, e in effs.items():
        click.echo(f"{pop:8s} efficiency mean {statistics.mean(e):.3f}  min {min(e):.3f}")
    zic, ziu = statistics.mean(effs["zic"]), statistics.mean(effs["ziu"])
    ok = zic >= 0.90 and zic > ziu
    click.echo(("PASS" if ok else "FAIL") + f": ZI-C {zic:.3f} >= 0.90 and > ZI-U {ziu:.3f}")
    if not ok:
        raise SystemExit(1)


@main.command()
@click.argument("card_path", type=click.Path(exists=True, dir_okay=False))
@click.argument("backend")
@click.option("--url", help="Override the backend URL.")
def ping(card_path, backend, url):
    """Send one real trading decision to a backend and show the reply."""
    card = load_card(card_path)
    spec = card.backends[backend]
    if spec.paid:
        raise click.ClickException("ping is for free backends; use run with --max-usd")
    if url:
        spec = spec.model_copy(update={"base_url": url})
    be = make_backend(backend, spec)
    pop = next(p for p in card.populations
               if backend in (p.buyers.backend, p.sellers.backend))
    r = build_runs(card, [pop.name], 1)[0]
    tid = next(t for t, p in r.policies.items() if getattr(p, "backend", None) == backend)
    pol, obs = r.policies[tid], r.market.observe(tid)
    req = pol.request(obs, "ping", 1, r.market.cfg.improvement_rule)
    resp = be.complete_many([req])[0]
    parsed = pol.parse(resp, obs) if pol.kind == "chat" else pol.parse(resp, obs, 1)
    click.echo(json.dumps({"backend": be.describe(), "ok": resp.ok, "error": resp.error,
                           "response": resp.text, "reasoning": resp.reasoning,
                           "parsed": [parsed[0].kind, parsed[0].price, parsed[1]],
                           "tokens": [resp.input_tokens, resp.output_tokens],
                           "latency_s": round(resp.latency_s, 2)}, indent=1, default=str))


@main.command()
@click.argument("run_dir", type=click.Path(exists=True, file_okay=False))
def export(run_dir):
    """Bundle a run into trace.json for the inspector."""
    click.echo(export_trace(Path(run_dir)))


@main.command()
@click.argument("run_dir", type=click.Path(exists=True, file_okay=False), required=False)
@click.option("--port", type=int, default=8770)
@click.option("--no-browser", is_flag=True)
def inspect(run_dir, port, no_browser):
    """Serve the trace inspector (optionally opening one run)."""
    url = f"http://127.0.0.1:{port}/viz/inspector/"
    if run_dir:
        trace = export_trace(Path(run_dir)).resolve()
        try:
            url += "?trace=/" + trace.relative_to(LAB_DIR).as_posix()
        except ValueError as e:
            raise click.ClickException("run_dir must be inside the lab directory") from e
    handler = functools.partial(http.server.SimpleHTTPRequestHandler, directory=str(LAB_DIR))
    srv = http.server.ThreadingHTTPServer(("127.0.0.1", port), handler)
    click.echo(f"inspector at {url}  (Ctrl-C to stop)")
    if not no_browser:
        webbrowser.open(url)
    srv.serve_forever()


if __name__ == "__main__":
    main()
