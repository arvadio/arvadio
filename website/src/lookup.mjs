// Search only a local, build-time vocabulary. Never send input to a service.
const topics = [
  ['Choose a quickstart','overview','where do i start|which quickstart|getting started'],
  ['Connect an existing agent','quickstart/existing','already have an agent|existing workflow|connect my graph'],
  ['ChatOpenAI quickstart','quickstart/openai','openai quickstart|set up chatopenai'],
  ['Preserve graph memory','persistence','lost history after restart|persist threads|keep chats after restart'],
  ['Cancel or replay','run-controls','stop generation|regenerate answer|repeat a turn|continue a response'],
  ['Share privately','sharing','share with phone|private lan|share on local network'],
  ['Check display output','generative-ui/debugging','missing widget|no interactive response|widget missing'],
  ['Report a bug','debugging/reports','export debug report|report an error|share diagnostics'],
  ['Trace a tool','tool-activity','tool events missing|show tool activity'],
  ['Tools and components','interactive/#extend-and-constrain-components','custom components|component sdk|register a component'],
  ['Custom previews','interactive/#custom-apps','generated apps|interactive apps|custom html|mini app'],
  ['Customize the chat','customize','themes|dark mode|custom ui|customization|logo|favicon'],
  ['Attachments','api-internals/#uploaded-documents','attachments|file upload|upload pdf|read a pdf|document input'],
  ['Human approval','workflows','human in the loop|human approval|interrupt|resume a workflow|review a draft'],
  ['CLI and server options','cli','cli|terminal|commands|show prompt|server settings'],
  ['Python functions','quickstart','plain python|without llm|without an llm'],
  ['Model integration boundaries','providers/#evaluate-another-model-or-endpoint','qwen|deepseek|chatdeepseek|hugging face|openrouter|cohere|vertex ai|azure openai|custom llm|openai compatible api'],
  ['Generative UI','interactive','generative ui|generativeui|create custom app|create mini app'],
  ['Rendering and schema validation','errors/#ui01','render ui|renderui|tool use failed|toolusefailed|schema version|schemaversion|missing schema version|tool call failed|model only returns text|not showing chart|ui not generated|tool call validation failed|component not rendering|invalid props|generative ui not working|schema error|tool calling error'],
  ['Response parity and system prompts','interactive/#why-a-response-can-differ','system prompt|response different|different response|generic response|prompt injection|tool description|answer shorter'],
  ['Streaming responses','streaming','stream|streaming|all at once|word by word|stops halfway|token by token|stream stops|reconnect failed|streaming not working'],
  ['Saved conversations','chat-history','threads|chat not saving|old chats disappeared|conversation resets|checkpointer|sqlite|chat history|threads not saving|history missing'],
  ['Provider setup and limitations','providers','groq|chatgroq|open ai|chat openai|gpt|gemini|google genai|google ai|genai|anthropic|claude|ollama|llama|chatollama|local llm|aws bedrock|amazon bedrock|mistral|chatmistralai|gpt oss|chatanthropic|chatgooglegenerativeai|chatgoogle generative ai'],
  ['Forms and submission','components/#inputs-and-local-calculations','form|collect user details|submit button|input fields|form submit not working'],
  ['Charts and plots','components/#charts-and-structured-content','bar graph|plot data|graph not displaying|chart|charts'],
  ['Inspect a run','diagnostics','inspector|agent is doing|tool arguments|activity'],
  ['Start a local server','cli','not starting|website not opening|address already in use|port already in use|connection refused|cloudflare'],
  ['Install the package','installation','module not found|no module named|pip install|uv add|modulenotfounderror|install error|import error'],
  ['Configuration and versions','reference','unexpected keyword argument|parameter not working|unknown option|create app|type error|typeerror'],
  ['Database access','errors/#db01','database locked|database is locked|sqlite error|operationalerror|database disk image is malformed'],
  ['Timeouts and connections','errors/#net01','timeout|readtimeout|apitimeouterror|connection timed out'],
  ['Error diagnosis','errors','400|401|403|404|429|500|502|503|error|exception|traceback'],
  ['LangGraph','first-graph','lang graph|langgraph'],
  ['LangChain','first-chain','lang chain|langchain']
]
function normalize(s) {
  return s.normalize('NFKC').replace(/([a-z])([A-Z])/g,'$1 $2').toLowerCase()
    .replace(/[^\p{L}\p{N}]+/gu,' ').trim()
}
function close(a,b) {
  if (a===b) return true
  if (Math.min(a.length,b.length)<4 || Math.abs(a.length-b.length)>1 || /\d/.test(a+b)) return false
  if (b.length>a.length) return close(b,a)
  let i=0
  while(a[i]===b[i]) i++
  if(a.length>b.length) return a.slice(i+1)===b.slice(i)
  return a.slice(i+1)===b.slice(i+1) ||
    (a[i]===b[i+1] && a[i+1]===b[i] && a.slice(i+2)===b.slice(i+2))
}
export function lookup(raw,catalog,approx=true) {
  if(raw.length>32768) return {tooLong:true,results:[]}
  const clean=raw.replace(/\x1b\[[0-9;]*m/g,'').replace(/^\s*File "[^"\n]*", line \d+.*$/gm,'')
  const query=normalize(clean)
  if(!query) return {results:[]}
  const joined=query.replaceAll(' ','')
  const words=query.split(' ')
  const window=words.length>128 ? words.slice(0,32).concat(words.slice(-96)) : words
  const padded=' '+query+' '
  const matches=new Map()
  function offer(label,route,score,alias) {
    const href='/'+route+(route.includes('#')?'':'/')
    if(score>(matches.get(href)?.score||0)) matches.set(href,{label,href,score,alias})
  }
  for(const [name,route] of Object.entries(catalog)){
    const key=normalize(name)
    if(route.startsWith("errors/") && name.length>32){
      if(clean.includes(name) || padded.includes(' '+key+' ')) offer('Troubleshoot '+route.split('#').at(-1).toUpperCase(),route,160)
      continue
    }
    if(!key) continue
    const exact=clean.trim()===name || clean.trim()==='arvadio.'+name
    const code=/^[A-Z]+\d\d$/.test(name)
    if(exact || (code && padded.includes(' '+key+' '))) offer(name,route,exact?200:115)
    else if(query===key || query===key.replaceAll(' ','')) offer(name,route,100)
    else if(key.length>=5 && padded.includes(' '+key+' ')) offer(name,route,34)
    else if(approx && key.length>=5 && close(joined,key.replaceAll(' ',''))) offer(name,route,42,name)
  }
  for(const [label,route,aliases] of topics){
    for(const term of aliases.split('|')){
      const tokens=term.split(' ')
      const exact=padded.includes(' '+term+' ') || joined===term.replaceAll(' ','')
      const fuzzy=!exact && approx && window.some((_,i)=>tokens.every((t,j)=>close(t,window[i+j]||'')))
      if(exact||fuzzy) offer(label,route,(route==='errors'?15:55)+Math.min(25,term.length)+(exact?10:0),fuzzy?term:undefined)
    }
  }
  return {results:[...matches.values()].sort((a,b)=>b.score-a.score).slice(0,3)}
}
