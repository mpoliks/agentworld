const assert=require('node:assert/strict')
const html=require('node:fs').readFileSync(__dirname+'/J11.html','utf8')
const source=html.split('<script>')[1].split('const el=')[0]
const frame=new Function(source+';return frame')()
assert.doesNotMatch(html,/fetch\(|XMLHttpRequest|<form|\bsrc=/)
for(const mixed of [false,true])for(const recheck of [false,true]){
  const outcome=frame(3,true,mixed,recheck).facts
  assert.equal(outcome['Combined net'],mixed?(recheck?80:60):80)
  assert.equal(outcome['B net'],mixed?16:0)
  assert.equal(outcome['Actual stock'],0)
  for(let i=0;i<4;i++){
    const seat=frame(i,false,mixed,recheck)
    assert.deepEqual(Object.keys(seat.facts),['Last seen','Estimated left','A net'])
    if(i<2||(!recheck&&i===2))assert.deepEqual(seat,frame(i,false,!mixed,recheck))
  }
}
assert.equal(frame(2,true,true,false).facts['Actual stock'],0)
assert.equal(frame(2,false,true,false).facts['Estimated left'],36)
assert.equal(frame(2,false,true,true).facts['Estimated left'],0)
new Function(html.split('<script>')[1].split('</script>')[0])
console.log('J11 timing and information checks passed')
