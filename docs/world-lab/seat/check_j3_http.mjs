// Only run via check_j3_http.py. Exercise the generated UI with a minimal DOM.
import assert from 'node:assert/strict'
import vm from 'node:vm'
const origin = process.argv[2]
assert.match(origin, /^http:\/\/127\.0\.0\.1:\d+$/)
const send = (path, options={}) => fetch(origin+path, {
  redirect:'error', ...options, headers:{Origin:origin, ...options.headers}
})
const home = await send('/')
assert.equal(home.headers.get('cache-control'),'no-store')
assert.equal((await send('/atlas')).status,404)
const html = await home.text()
const state = async () => (await send('/state')).json()
const first = await state()
const attempt = async (token=first.token, extra={}, source=origin) =>
  (await send('/step',{method:'POST', headers:{'Content-Type':'application/json',Origin:source},
    body:JSON.stringify({token,day:1,acts:{source:'collector',...extra}})})).status
assert.equal(await attempt('invalid'),403)
assert.equal(await attempt(first.token,{},'https://example.invalid'),403)
assert.equal(await attempt(first.token,{plan:[]}),400)
assert.deepEqual(await state(),first)

function element(){
  return {value:'',textContent:'',children:[],dataset:{},style:{setProperty(){}},
    replaceChildren(){this.children=[]},append(child){this.children.push(child)},
    after(child){nodes.set(child.id,child)},setAttribute(){}}
}
const nodes = new Map(Array.from(html.matchAll(/\bid="([^"]+)"/g), m=>[m[1],element()]))
const get = id=>nodes.get(id)
const document = {getElementById:get,createElement:element,querySelectorAll:()=>[]}
const script = html.split('<script>')[1].split('</script>')[0]
await vm.runInNewContext(script,{document,fetch:send})
assert.match(get('day').textContent,/Day 1 /)
get('command').value='remember synthetic'
await get('delegate').onclick()
assert.match(get('notice').textContent,/Clear/)
get('commands').onsubmit({preventDefault(){}})
await get('delegate').onclick()
assert.match(get('notice').textContent,/Clear/)
assert.deepEqual(await state(),first)
await get('commit').onclick({type:'click'})
assert.equal(await attempt(),400)
const action=get('delegate').onclick()
await get('delegate').onclick()
await action
assert.equal(get('previous').textContent,'Day 2 · Scripted collector')
get('scrub').oninput({target:{value:'1'}})
assert.equal(get('previous').textContent,'Day 1 · Direct input')
assert.equal(get('delegate').disabled,true)
get('now').onclick()
await get('commit').onclick({type:'click'})
assert.equal(get('previous').textContent,'Day 3 · Direct input')
assert.equal((await state()).frames.length,4)
