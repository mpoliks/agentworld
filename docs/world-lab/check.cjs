const fs = require('node:fs'), vm = require('node:vm'), assert = require('node:assert/strict')
const script=fs.readFileSync(__dirname+'/index.html','utf8').split('<script>')[1].split('</script>')[0]
const nodes={}
const document={getElementById(id){return nodes[id]??={selectedIndex:0,value:'51000',setAttribute(){}}},querySelectorAll(){return []}}
vm.runInNewContext(script+`
assert.match($('view').innerHTML,/\\+0.559/)
for(const m of [0,1,2]){
 $('policy').selectedIndex=m
 const total=seeds.reduce((a,s)=>a+effects(s)[0],0)/128
 assert.equal(total,m===2?0:.55859375)
}
$('policy').selectedIndex=0
switchView(true)
assert.equal($('view').innerHTML.split('onclick="choose(').length,65)
choose(codes('51000').indexOf('W'))
assert.equal($('owner').textContent,3)
$('policy').selectedIndex=1;render()
assert.equal($('owner').textContent,0)
assert.equal($('crew').textContent,6)
$('weather').selectedIndex=1;render()
assert.equal($('crew').textContent,2)
switchView(false)
assert.match($('view').innerHTML,/±0.000/)
`,{document,assert})
