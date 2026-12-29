"""One cached frame only. No world reference."""
from html import escape
from serve import E, SEE

STYLE="""
.tiles{display:grid;gap:4px;overflow-x:auto;padding:5px;background:#091b27;border-radius:12px}
.tiles .tile{box-sizing:border-box;min-height:78px;background:#173344;border:1px solid #335469;
padding:6px;border-radius:6px;font:13px/1.3 system-ui;text-align:left;color:#c5d5df;overflow-wrap:anywhere}
.tiles .source{background:#124742;color:#bcfff2;border-color:#52baa7}
.tiles .here{box-shadow:inset 0 0 0 2px #ffd17a}
.tiles button:hover,.tiles button:focus-visible{outline:2px solid white;outline-offset:-2px;background:#206458}
.tiles span{display:block;font-variant-numeric:tabular-nums}
.tiles strong{display:block;color:#ffdd97}
.tiles b{display:block;font-size:15px}
"""


def render_map(frame,options):
    if not frame['awake']:
        return '<p>No current local sight.</p>'
    x,y=frame['at']
    size=frame['size']
    xs=range(max(0,x-SEE),min(size,x+SEE+1))
    ys=range(max(0,y-SEE),min(size,y+SEE+1))
    sites={tuple(s['at']):s for s in frame['sites']}
    people={}
    for p in frame['others']:
        people.setdefault(tuple(p['at']),[]).append(escape(p['name']))
    out=['<h2>In sight · surface stocks</h2>',
         '<p>Coordinates run right and down. E means energy. Gold marks your seat.</p>']
    if any(k.startswith('site-') for k in options):
        out.append('<p>Select an energy tile to review a plan. The same choices appear below.</p>')
    out.append(f'<section class="tiles" aria-label="Local tiles" style="grid-template-columns:repeat({len(xs)},minmax(75px,1fr))">')
    for j in ys:
        for i in xs:
            at=(i,j)
            cell=[f'<span>{i},{j}</span>']
            classes=['tile']
            site=sites.get(at)
            key=f'site-{i}-{j}'
            if site:
                kind='E' if site['what']==E else escape(site['what'])
                cell.append(f'<b>{kind} {site["left"]:.2f}</b>')
            if at==(x,y):
                classes.append('here')
                cell.append('<strong>You</strong>')
            for name in people.get(at,[]):
                cell.append(f'<span>{name}</span>')
            tag='div'
            attrs=''
            if site and site['what']==E and site['left']>0 and key in options:
                classes.append('source')
                tag='button'
                attrs=f' form="orders" type="submit" name="choice" value="{key}"'
            out.append(f'<{tag} class="{" ".join(classes)}"{attrs}>{"".join(cell)}</{tag}>')
    return ''.join(out)+'</section>'
