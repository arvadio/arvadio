"""Presentation overrides for the Streamlit shell and a native clipboard button."""

import streamlit as st

STYLE = """<style>
:root{color-scheme:dark}
.stApp,[data-testid=stHeader],[data-testid=stBottomBlockContainer], [data-testid=stBottom] > div{background:#212121;color:#f3f3f3}
[data-testid=stSidebar]{background:#171717;color:#eee;border:0}
[data-testid=stSidebarContent] {padding-inline:0}
[data-testid=stSidebarUserContent]{padding:0 .85rem 1rem}
[data-testid=stSidebar] [data-testid=stVerticalBlock]{gap:.36rem}
[data-testid=stSidebar] button[kind]{justify-content:flex-start;border:0;border-radius:10px;min-height:2.55rem;background:transparent;color:#eee;padding-inline:.85rem;text-align:left}
[data-testid=stSidebar] button[kind]:hover,[data-testid=stSidebar] button[kind=secondary]{background:#303030}
[data-testid=stSidebar] button[kind=primary]{font-weight:600}
[data-testid=stSidebar] [data-testid=stCaptionContainer]{margin:1.15rem .8rem .3rem;color:#aaa}
[data-testid=stSidebar] [data-baseweb=input]{background:#232323;border-radius:12px}
[data-testid=stSidebar] input{color:#eee}
[data-testid=stSidebar] details {border:0}
[data-testid=stSidebar] summary {color:#aaa;font-size:.85rem}
[data-testid=stMainBlockContainer],[data-testid=stBottomBlockContainer]{max-width:51rem;padding-inline:1.5rem}
[data-testid=stMainBlockContainer]{padding-top:4rem;padding-bottom:6rem}
.claris-bar{position:fixed;top:0;z-index:90;padding:1rem .4rem;background:#212121;font-weight:600;font-size:1.04rem;letter-spacing:-.025em}
.claris-greeting{text-align:center;font-size:clamp(1.6rem,4vw,2rem);font-weight:550;letter-spacing:-.035em;margin:clamp(5rem,25vh,19rem) auto 1.1rem;line-height:1.25}
.claris-user{background:#303030;margin:1rem 0 1rem auto;max-width:78%;width:fit-content;white-space:pre-wrap;overflow-wrap:anywhere;padding:.7rem 1.15rem;border-radius:1.5rem;line-height:1.55;color:#f7f7f7}
[data-testid=stMain] [data-testid=stMarkdownContainer] p{font-size:1rem;line-height:1.75}
[data-testid=stChatInput]{background:#303030;border:1px solid #414141;border-radius:1.8rem;padding:.45rem .55rem .45rem 1rem;box-shadow:0 3px 12px #0002}
[data-testid=stChatInput] textarea{color:#fafafa;background:transparent}
[data-testid=stChatInput] textarea::placeholder{color:#aaa}
[data-testid=stChatInputSubmitButton]{border-radius:50%;background:#fafafa;color:#212121}
[data-testid=stChatInputSubmitButton]:disabled{background:#555}
[data-testid=stBottomBlockContainer]{padding-bottom:1.3rem}
.st-key-welcome [data-testid=stChatInput]{margin:0 auto}
.st-key-activity details{border:0}
.st-key-activity summary{color:#bbb}
@media(max-width:700px){.claris-bar{left:3.5rem}.claris-user{max-width:90%}[data-testid=stMainBlockContainer],[data-testid=stBottomBlockContainer]{padding-inline:1rem}}
[data-testid=stHeader]{background:transparent}
[data-testid=stMainBlockContainer]{padding-top:3.4rem}
[data-testid=stChatInput]>div{border:0!important;box-shadow:none!important}
[data-testid=stChatInput]:focus-within{border-color:#676767}
[data-testid=stSidebar] [data-testid=stButton] button[kind]>div{justify-content:flex-start;text-align:left}
.claris-bar{top:0;left:3.6rem;background:transparent;z-index:999991;pointer-events:none}
@media(min-width:701px){[data-testid=stAppViewContainer]:has([data-testid=stSidebar][data-collapsed=false]) .claris-bar{left:auto}}
.claris-note{font-size:14px;text-align:center;color:#aaa;margin:-1rem auto 1rem}
.claris-brand{font-size:1.1rem;font-weight:600;padding:.4rem .8rem 1rem;display:flex;align-items:center;gap:.6rem}
.claris-brand:before{content:"";width:1.2rem;height:1.2rem;border:3px solid #eee;border-right-color:transparent;border-radius:50%;outline:1px solid #aaa;outline-offset:3px}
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
