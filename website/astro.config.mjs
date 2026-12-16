import { defineConfig } from 'astro/config'
import starlight from '@astrojs/starlight'

export default defineConfig({
  site: 'https://arvadio.github.io',
  base: '/',
  integrations: [starlight({
    title: 'Arvadio',
    logo: { src: './src/assets/logo.png' },
    favicon: '/favicon.png',
    social: [{icon: 'github', label: 'GitHub', href: 'https://github.com/arvadio/arvadio'}],
    editLink: {baseUrl: 'https://github.com/arvadio/arvadio/edit/main/website/'},
    customCss: ['./src/theme.css'],
    components: {Search:'./src/components/Search.astro',Footer:'./src/components/Footer.astro',PageTitle:'./src/components/PageTitle.astro',Head:'./src/components/Head.astro',Hero:'./src/components/Hero.astro',SocialIcons:'./src/components/Links.astro'},
    sidebar: [
      {label:'Start here',items:['installation','quickstart','versions',{slug:'examples',label:'Project examples',badge:'Try it'},'providers','concepts','customize']},
      {label:'Guided tutorials',items:['meridian','first-chain','first-graph','interactive','support-desk']},
      {label:'LangChain',collapsed:true,items:['langchain/models','langchain/chains','langchain/agents','langchain/tools','langchain/retrieval','langchain/rag','langchain/uploads','langchain/structured-output','langchain/middleware','langchain/fallbacks']},
      {label:'LangGraph',collapsed:true,items:['langgraph/graphs','langgraph/state','langgraph/routing','langgraph/command','langgraph/send','langgraph/subgraphs','langgraph/functional','workflows','langgraph/context','langgraph/store','langgraph/recovery']},
      {label:'Memory and streaming',items:['chat-history','memory/savers','memory/async','streaming']},
      {label:'Production and operations',collapsed:true,items:['deployment','production','distributed','benchmarks','operations','clients','testing','errors','troubleshooting']},
      {label:'Reference',items:['reference','api-internals','runtime','components','diagnostics','protocol','cli','compatibility']},
      {label:'Community',items:[{label:'Contribute to Arvadio',link:'https://github.com/arvadio/arvadio/blob/main/CONTRIBUTING.md'},{label:'Get help',link:'https://github.com/arvadio/arvadio/blob/main/SUPPORT.md'},{label:'Report a problem',link:'https://github.com/arvadio/arvadio/issues/new/choose'}]},
    ]
  })]
})
