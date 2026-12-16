// Export only published pages. Preserve fenced Python and shell examples verbatim.
import { existsSync, mkdirSync, readdirSync, readFileSync, writeFileSync } from 'node:fs'
import { dirname } from 'node:path'
import { parse } from 'yaml'

const root = 'https://arvadio.github.io/'
const version = JSON.parse(readFileSync('package.json', 'utf8')).version
const docs = 'src/content/docs'
const intro = `# Arvadio

> Arvadio — Build beyond the prototype. A Python framework for conversational AI with LangChain and LangGraph. These are the official guides for version ${version}.

Use Python 3.11–3.14. Check the installed version with arvadio --version.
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
const groups = new Map()
const full = [intro]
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
    if (/^(import .* from |<\/?CardGrid>|<Dispatch\/>)/.test(line)) return ''
    return line.replace(/^<LinkCard title="([^"]+)" description="([^"]+)" href="([^"]+)" \/>$/, '- [$1]($3): $2')
      .replaceAll('](/', '](' + root)
  }).join('\n').trim()
  const guide = `# ${title}\n\nSource: ${root}${route}\n\n${body}\n`
  mkdirSync(dirname('dist/' + path), {recursive:true})
  writeFileSync('dist/' + path, guide)
  full.push(guide)
}
const index = [...groups].map(([name, links]) => '## ' + name + '\n\n' + links.join('\n'))
writeFileSync('dist/llms.txt', [intro, ...index].join('\n\n') + '\n')
writeFileSync('dist/llms-full.txt', full.join('\n---\n\n'))
