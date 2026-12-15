"""Presentation overrides for the Streamlit shell and a native clipboard button."""

import streamlit as st

STYLE = """<style>
:root{color-scheme:dark;--ink:#f3f3f4;--muted:#a1a1a6;--surface:#212121;--rail:#181818}
.stApp,[data-testid=stBottomBlockContainer],[data-testid=stBottom]>div{background:var(--surface);color:var(--ink);font-family:Inter,-apple-system,BlinkMacSystemFont,"Segoe UI",sans-serif}
[data-testid=stHeader]{background:linear-gradient(var(--surface) 65%,transparent);pointer-events:none}
[data-testid=stHeader] button{pointer-events:auto}
[data-testid=stSidebar]{contain:layout;background:var(--rail);color:var(--ink);border:0}
[data-testid=stSidebarUserContent]{padding:0 0 4rem}
[data-testid=stSidebar] [data-testid=stVerticalBlock]{gap:.24rem}
[data-testid=stSidebar] button[kind]{justify-content:flex-start;border:0;border-radius:10px;min-height:2.5rem;background:transparent;color:#eee;padding-inline:.8rem;text-align:left}
[data-testid=stSidebar] button[kind]>div{justify-content:flex-start;text-align:left}
[data-testid=stSidebar] button[kind]:hover,.st-key-current{background:#303030;border-radius:10px}
[data-testid=stSidebar] button[kind=primary]{font-weight:550}
[data-testid=stSidebar] [data-testid=stCaptionContainer]{margin:1.3rem .8rem .35rem;color:var(--muted);font-weight:500}
[data-testid=stSidebar] [data-baseweb=input]{border:1px solid transparent;background:transparent;border-radius:10px}
[data-testid=stSidebar] [data-baseweb=input]:focus-within{background:#242424;border-color:#414141}
[data-testid=stSidebar] input{color:var(--ink)}
[data-testid=stSidebar] input::placeholder{color:#e4e4e6}
.st-key-current [data-testid=stPopover] button{padding:.35rem!important;min-width:36px;max-width:36px}
.st-key-current [data-testid=stPopover] [data-testid=stMarkdownContainer],.st-key-current [data-testid=stPopover] svg,.st-key-current [data-testid=stPopover] [data-testid=stIconMaterial]:last-child{display:none}
.st-key-current [data-testid=stPopover] button:before{content:"•••";font-size:12px;letter-spacing:2px;color:#aaa}
.st-key-current [data-testid=stPopover] [data-testid=stIconMaterial]{display:none}
.source{position:fixed;bottom:0;left:0;display:flex;align-items:center;gap:.65rem;font-size:.79rem;color:var(--muted);padding:1.2rem 1.65rem;background:var(--rail);border-top:1px solid #292929;width:100%;pointer-events:none}
.source span{width:7px;height:7px;border-radius:50%;background:#7ac5b5;box-shadow:0 0 0 4px #7ac5b51a}
.brand{display:flex;align-items:center;gap:.75rem;font-size:1.08rem;font-weight:620;letter-spacing:-.04em;padding:.15rem .8rem 1.35rem}
.mark{display:inline-block;width:1.5rem;aspect-ratio:1;border-radius:50%;background:conic-gradient(from 40deg,transparent 0 16%,#9ca3ff 20%,#c0afff 44%,#d6f3ff 78%,white 96%,transparent 100%);mask:radial-gradient(circle,transparent 31%,black 33% 43%,transparent 45% 51%,black 53% 70%,transparent 71%)}
[data-testid=stMainBlockContainer],[data-testid=stBottomBlockContainer]{max-width:51rem;padding-inline:1.5rem}
[data-testid=stMainBlockContainer]{padding-top:3.65rem;padding-bottom:6rem}
.claris-bar{position:fixed;top:0;left:3.55rem;z-index:999991;padding:1rem 0;font-weight:550;font-size:1.04rem;letter-spacing:-.025em;pointer-events:none}
@media(min-width:701px){[data-testid=stAppViewContainer]:has([data-testid=stSidebar][data-collapsed=false]) .claris-bar{left:auto}}
.claris-greeting{display:flex;flex-direction:column;align-items:center;gap:1.35rem;text-align:center;font-size:clamp(1.7rem,3.2vw,2.12rem);font-weight:540;letter-spacing:-.048em;margin:clamp(2rem,18vh,14rem) auto .9rem;line-height:1.2}
.claris-greeting .mark{width:3.1rem}
.claris-note{font-size:.94rem;text-align:center;color:#aaa;margin:-.5rem auto 1rem}
.claris-user{background:#323232;margin:1.2rem 0 .8rem auto;max-width:78%;width:fit-content;white-space:pre-wrap;overflow-wrap:anywhere;padding:.72rem 1.2rem;border-radius:1.45rem;line-height:1.58;color:#fafafa}
[data-testid=stMain] [data-testid=stMarkdownContainer] p{font-size:1rem;line-height:1.76}
[data-testid=stChatInput]{background:#303030;border:1px solid #424242;border-radius:2rem;padding:.38rem .42rem .38rem .7rem;box-shadow:0 4px 18px #0002}
[data-testid=stChatInput]>div{border:0!important;box-shadow:none!important;background:transparent}
[data-testid=stChatInput]:focus-within{border-color:#646464}
[data-testid=stChatInput] textarea{color:#fafafa;background:transparent;font-size:1rem}
[data-testid=stChatInput] textarea::placeholder{color:#b3b3b7}
[data-testid=stChatInputSubmitButton]{border-radius:50%;background:#fafafa;color:#212121}
[data-testid=stChatInputSubmitButton]:disabled{background:#535353;color:#adadb1}
[data-testid=stBottomBlockContainer]{padding-bottom:1.35rem}
.st-key-starters{margin-top:.4rem}
.st-key-starters button[kind]{border-radius:2rem;background:transparent;border:1px solid #404040;color:#c3c3c6;padding:.4rem .8rem;min-height:2.4rem}
.st-key-starters button[kind]:hover{background:#313131;border-color:#595959;color:#fff}
.st-key-starters button[kind] p{font-size:.84rem!important}
.st-key-starters [data-testid=stIconMaterial]{color:#c3bcf8}
.st-key-activity details{border:0}
.st-key-activity summary{color:#bbb}
.st-key-stop{position:fixed;bottom:1.3rem;left:50%;z-index:99}
.st-key-stop button{background:#303030;border:1px solid #494949;border-radius:2rem}
@media(max-width:700px){.claris-user{max-width:90%}[data-testid=stMainBlockContainer],[data-testid=stBottomBlockContainer]{padding-inline:1rem}.claris-greeting{margin-top:12vh}.st-key-stop{transform:translateX(-50%)}}
</style>"""

copy_action = st.components.v2.component(
    "claris_copy",
    html="""
<button aria-label="Copy response" title="Copy response"><svg width="17" height="17" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.7"><rect x="8" y="8" width="13" height="13" rx="3"/><path d="M15 5V4a1 1 0 0 0-1-1H5a2 2 0 0 0-2 2v9a1 1 0 0 0 1 1h1"/></svg></button><span role="status"></span>
""",
    css="""button{border:0;background:transparent;color:#b8b8b8;padding:5px;cursor:pointer;border-radius:6px;vertical-align:middle}button:hover{background:#393939;color:white}span{color:#ccc;font:12px system-ui;margin-left:6px}""",
    js="""
export default function({parentElement,data}){
 const btn=parentElement.querySelector('button'), status=parentElement.querySelector('span');
 btn.onclick=async()=>{
  try {await navigator.clipboard.writeText(data);status.textContent='Copied'}
  catch {status.textContent='Select the reply to copy it. Clipboard access requires HTTPS.'}
  setTimeout(()=>status.textContent='',2400)
 }
}
""",
)
