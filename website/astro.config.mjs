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
    components: {Head:'./src/components/Head.astro',Hero:'./src/components/Hero.astro',SocialIcons:'./src/components/Links.astro'},
    sidebar: [
      {label:'Get started',items:['installation','first-chain','first-graph','quickstart',{slug:'examples',label:'Project examples',badge:'Try it'},'providers','concepts','customize']},
      {label:'LangChain',items:['langchain/models','langchain/chains','langchain/agents','langchain/tools','langchain/retrieval','langchain/rag','langchain/uploads','langchain/structured-output','langchain/middleware','langchain/fallbacks']},
      {label:'LangGraph',items:['langgraph/graphs','langgraph/state','langgraph/routing','langgraph/command','langgraph/send','langgraph/subgraphs','langgraph/functional','workflows','langgraph/context','langgraph/store','langgraph/recovery']},
      {label:'Memory and streaming',items:['chat-history','memory/savers','memory/async','streaming']},
      {label:'Operations',items:['deployment','testing','errors','troubleshooting']},
      {label:'Reference',items:['reference','cli','compatibility']},
    ]
  })]
})
