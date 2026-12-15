import { defineConfig } from 'astro/config'
import starlight from '@astrojs/starlight'

export default defineConfig({
  site: 'https://arvadio.github.io',
  base: '/',
  integrations: [starlight({
    title: 'Arvadio',
    logo: { src: './src/assets/logo.png' },
    favicon: '/logo.png',
    social: [{icon: 'github', label: 'GitHub', href: 'https://github.com/arvadio/arvadio'}],
    editLink: {baseUrl: 'https://github.com/arvadio/arvadio/edit/main/website/'},
    customCss: ['./src/theme.css'],
    sidebar: [
      {label:'Get started',items:['quickstart','concepts','customize']},
      {label:'LangChain',items:['langchain/models','langchain/chains','langchain/agents','langchain/tools','langchain/retrieval','langchain/structured-output','langchain/middleware']},
      {label:'LangGraph',items:['langgraph/graphs','langgraph/state','langgraph/routing','langgraph/subgraphs','langgraph/functional','workflows','langgraph/context']},
      {label:'Memory and streaming',items:['chat-history','memory/savers','memory/async','streaming']},
      {label:'Ship and maintain',items:['deployment','testing','troubleshooting']},
      {label:'Reference',items:['reference','cli','compatibility']},
    ]
  })]
})
