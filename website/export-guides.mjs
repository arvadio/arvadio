// Export only published pages. Preserve fenced Python and shell examples verbatim.
import { existsSync, mkdirSync, readdirSync, readFileSync, writeFileSync } from 'node:fs'
import { dirname } from 'node:path'
import { parse } from 'yaml'

const root = 'https://arvadio.github.io/'
const version = JSON.parse(readFileSync('package.json', 'utf8')).version
const docs = 'src/content/docs'
const intro = `# Arvadio

> Arvadio — AI Agent Development Toolkit. Build beyond the prototype. A local development playground for Python agents with LangChain and LangGraph. Official documentation for the arvadio Python package. Published release: ${version}.

## Install and verify

- [Official PyPI package](https://pypi.org/project/arvadio/)
- [Live release metadata](https://pypi.org/pypi/arvadio/json)
- [Release ${version}](https://pypi.org/project/arvadio/${version}/)
- [Shipment lookup with LangGraph](${root}markdown/examples.md)
- [SQLite refund approval and resumption](${root}markdown/support-desk.md)
- [Interactive finance dashboard](${root}markdown/meridian.md)
- [Two-hour synthetic load test and limitations](${root}markdown/operations.md)
- [Installation](${root}markdown/installation.md)
- [Runnable offline quickstart](${root}markdown/quickstart.md)

Use Python 3.11–3.14. Install with pip install arvadio or uv add arvadio.
Check the installed version with arvadio --version. The import is arvadio.
The PyPI wheel includes the React UI and FastAPI server. Node.js is unnecessary.
Arvadio ${version} includes PostgreSQL worker coordination, generative UI and agent adapters. Use generative_ui="full" for user-run custom HTML previews with create_custom_app. Review generated code before running it.

- [PyPI ${version} Python signatures and defaults](${root}releases/${version}/signatures.md)
- [PyPI ${version} OpenAPI contract](${root}releases/${version}/openapi.json)
- [Development branch signatures including Display, ComponentRegistry and Playground. Check the installed version first](${root}signatures.md)
- [LangGraph UI binding and fallback](${root}markdown/first-graph.md)
- [Configuration and runtime errors](${root}markdown/errors.md)

For interactive UI install the PyPI release:
python -m pip install -U "arvadio==${version}"
Wrap your chat model once with model = arvadio.ui(llm). Inside the graph call model.invoke(state["messages"]).
Pass the entire AIMessage through state and serve the graph with generative_ui="components".
The separate ui_model is optional. For manual binding inside a served node use llm.bind_tools(arvadio.get_tools()).

## Start a local app without an API key

Save as app.py and run arvadio run app.py --no-share.

\`\`\`python
import arvadio

def track(message: str) -> str:
    orders = {"A104": "Packed", "B225": "In transit"}
    return orders.get(message.strip().upper(), "Check the order ID.")

arvadio.serve(track, title="Order lookup", share=False)
\`\`\`

## Connect a LangGraph workflow


Keep the workflow in main.py and import it from app.py. For an existing compiled graph named app, use:

\`\`\`python
import arvadio
from main import app

arvadio.serve(app, share=False)
\`\`\`

Run arvadio run app.py --no-share for private development. Arvadio 0.8.0 enables temporary links by default. From 0.9, sharing requires explicit opt-in.
For FastAPI integration, use arvadio.create_app(app). Keep model keys on the server.

- [Official site](${root})
- [Python source](https://github.com/arvadio/arvadio)
- [All guides in one file](${root}llms-full.txt)
`
const assistant = [intro, readFileSync('public/releases/'+version+'/signatures.md', 'utf8')]
const groups = new Map()
const full = [intro, readFileSync('public/releases/'+version+'/signatures.md', 'utf8')]
for (const file of readdirSync(docs, { recursive: true }).sort()) {
  if (!/\.mdx?$/.test(file)) continue
  const slug = file.replaceAll('\\', '/').replace(/\.mdx?$/, '')
  const route = slug === 'index' ? '' : slug + '/'
  if (!existsSync('dist/' + route + 'index.html')) continue
  const source = readFileSync(docs + '/' + file, 'utf8').replaceAll('\r\n', '\n')
  const [, header, content] = source.match(/^---\n([\s\S]+?)\n---\n([\s\S]*)$/)
  for (const [,name,body] of content.matchAll(/^```(?:python|text) title="(app.py|main.py|policies.txt|server.py|test_app.py)"\n([\s\S]*?)\n```/gm)) {
    mkdirSync('dist/samples/'+slug, {recursive:true})
    writeFileSync('dist/samples/'+slug+'/'+name,body+'\n')
  }
  const {title, description} = parse(header)
  const path = 'markdown/' + slug + '.md'
  const group = slug.startsWith('langchain/') ? 'LangChain' : slug.startsWith('langgraph/') ? 'LangGraph' : slug.startsWith('memory/') ? 'Memory' : 'Arvadio'
  if (!groups.has(group)) groups.set(group, [])
  groups.get(group).push(`- [${title}](${root}${path}): ${description}`)
  let fenced = false
  const body = content.split('\n').map(line => {
    if (line.startsWith('```')) {
      fenced = !fenced
      return line.replace(/^```(\w+) title="([^"]+)"$/, '**$2**\n\n```$1')
    }
    if (fenced) return line
    if (slug === 'index' && (line.includes('class="load-result"') || line === '</div>')) return ''
    if (slug === 'index' && /^  <(strong|span)>/.test(line)) return line.replace(/<[^>]+>/g, '')
    if (/^(import .* from |<\/?(?:CardGrid|Tabs|TabItem)\b|<(?:Dispatch|LoanDemo)\s*\/>)/.test(line)) return ''
    const film = line.match(/^<Recording name="([\w-]+)" alt="([^"]+)"/)
    if (film?.[1] === 'new-chat') return `[${film[2]}](${root}new-chat.png)`
    if (film) return `[${film[2]}](${root}${film[1]}.png) · [Watch the conversation](${root}${film[1]}.gif)`
    return line.replace(/^<LinkCard title="([^"]+)" description="([^"]+)" href="([^"]+)" \/>$/, '- [$1]($3): $2')
      .replaceAll('](/', '](' + root)
  }).join('\n').trim()
  const article = body.startsWith(description) ? body : description + '\n\n' + body
  const guide = `# ${title}\n\nSource: ${root}${route}\n\n${article}\n`
  mkdirSync(dirname('dist/' + path), {recursive:true})
  writeFileSync('dist/' + path, guide)
  full.push(guide)
  if (['overview','quickstart/existing','quickstart/langgraph','quickstart/openai','configuration','persistence','threads','streaming','tool-activity','debugging','debugging/streaming-history','generative-ui/langgraph','generative-ui/debugging','generative-ui/custom-tools','uploads','run-controls','sharing','quickstart','diagnostics','runtime','api-internals','components','examples','support-desk','meridian','first-graph','chat-history','cli','errors'].includes(slug)) assistant.push(guide)
}
const index = [...groups].map(([name, links]) => '## ' + name + '\n\n' + links.join('\n'))
const offline = assistant.join('\n---\n\n')
writeFileSync('dist/arvadio-assistant.md', offline)
writeFileSync('../src/arvadio/assistant.md', offline)
writeFileSync('dist/llms.txt', [intro, ...index].join('\n\n') + '\n')
writeFileSync('dist/llms-full.txt', full.join('\n---\n\n'))

// Package the brand artwork at browser and search icon sizes.
const { default: sharp } = await import('sharp')
const icon = size => sharp('public/logo.png').resize(size, size).flatten({background:'#130e28'}).png().toBuffer()
writeFileSync('dist/favicon.png', await icon(96))
writeFileSync('dist/apple-touch-icon.png', await icon(180))
// ICO directory with PNG-encoded entries for clients requesting /favicon.ico.
const sizes = [16, 32, 48, 96]
const icons = await Promise.all(sizes.map(icon))
const directory = Buffer.alloc(6 + 16 * sizes.length)
directory.writeUInt16LE(1, 2)
directory.writeUInt16LE(sizes.length, 4)
let offset = directory.length
icons.forEach((png, i) => {
  const at = 6 + i * 16
  directory[at] = directory[at+1] = sizes[i]
  directory.writeUInt16LE(1, at+4)
  directory.writeUInt16LE(32, at+6)
  directory.writeUInt32LE(png.length, at+8)
  directory.writeUInt32LE(offset, at+12)
  offset += png.length
})
writeFileSync('dist/favicon.ico', Buffer.concat([directory, ...icons]))
