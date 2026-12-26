import assert from 'node:assert/strict'
import {readFileSync,statSync} from 'node:fs'
import {lookup} from './src/lookup.mjs'
const catalog=JSON.parse(readFileSync(new URL('./src/catalog.json',import.meta.url)))
const groups={
 tasks:[['keep chats after restart','persistence'],['repeat a turn','run-controls'],['streamnodes','streaming'],['filemapper','uploads'],['already have an agent','quickstart/existing'],['export debug report','debugging/reports'],['show tool activity','tool-activity'],['private lan','sharing'],['missing widget','generative-ui/debugging']],
 separator:[['verifydisplay','interactive/#verify-display-data-against-a-trusted-source'],['renderUI failed','errors/#ui01'],['render-ui','errors/#ui01'],['toolusefailed','errors/#ui01'],['/spec/schema_version','errors/#ui01'],['stream=True','streaming']],
 typo:[['Arvdio strem','streaming'],['arvadio threds','chat-history'],['Arvadio streeming','streaming'],['missing schema versoin','errors/#ui01'],['genrative ui','interactive']],
 symptom:[['response not coming word by word','streaming'],['old chats disappeared','chat-history'],['submit button does nothing','components'],['why is my response different','interactive'],['where can i see tool arguments','diagnostics'],['chart not showing','components']],
 traceback:[['File "main.py", line 45\nModuleNotFoundError: No module named arvadio','installation'],['\x1b[31mGroq HTTP 400\n{"error":{"code":"tool_use_failed","message":"render_ui /spec/schema_version"}}','errors/#ui01'],['Traceback\nTypeError: unexpected keyword argument generative_ui','reference']],
 discovery:[["can I chat without an LLM","quickstart"],["how do I upload PDF files","api-internals/#uploaded-documents"],["where are my terminal commands","cli"],["custom components","interactive/#extend-and-constrain-components"],["human-in-the-loop","workflows"],["ChatDeepSeek","providers"],["ChatMistralAI","providers"],["azure openai","providers"],["change dark mode","customize"]],
 provider:[['ChatOpenAI','providers'],['gemini not showing charts','providers'],['Groq tool call failed','providers']],
}
let failures=0
const start=performance.now()
for(const [name,route] of Object.entries(catalog)){
  assert.equal(lookup(name,catalog).results[0]?.href,'/'+route+(route.includes('#')?'':'/'),name)
}
for(const [group,items] of Object.entries(groups)){
  let one=0,three=0
  for(const [query,target] of items){
    const rank=lookup(query,catalog).results.findIndex(r=>r.href.startsWith('/'+target))
    if(rank===0)one++
    if(rank>=0)three++
    else console.error('Miss',query,target)
  }
  console.log(group,{one,three,total:items.length})
  if(three/items.length<.9)failures++
}
assert.equal(failures,0)
assert.equal(lookup('x'.repeat(32769),catalog).tooLong,true)
assert.equal(lookup('zzzzqqqq',catalog).results.length,0)
assert(!JSON.stringify(lookup('<script>alert("secret-placeholder")</script> UI01',catalog)).includes('secret-placeholder'))
assert(!lookup('threds',catalog,false).results.some(r=>r.alias))
console.log(Object.keys(catalog).length,'identifiers,',statSync(new URL('./src/catalog.json',import.meta.url)).size,'bytes,',performance.now()-start,'ms total')
