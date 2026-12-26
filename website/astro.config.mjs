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
      {label:'Get started',items:['overview','installation','quickstart/existing','quickstart/openai','quickstart/langgraph',{slug:'quickstart',label:'Offline quickstart'}]},
      {label:'Playground',items:['configuration','streaming','threads','persistence','uploads','tool-activity',{slug:'workflows',label:'Human-in-the-loop'},'run-controls','sharing']},
      {label:'Generative UI',items:[{slug:'interactive',label:'Overview and modes'},'generative-ui/models','generative-ui/langgraph','components','generative-ui/custom-components','generative-ui/custom-tools','generative-ui/custom-apps','generative-ui/state-events','generative-ui/compatibility','generative-ui/debugging']},
      {label:'Customization',collapsed:true,items:['customize','customization/theme','customization/branding','customization/layout','customization/messages','customization/extensions','customization/css-localization']},
      {label:'Debugging and troubleshooting',items:['debugging','errors','diagnostics','debugging/streaming-history','debugging/tools-graphs','debugging/reports','troubleshooting']},
      {label:'Integrations',collapsed:true,items:['providers','compatibility','chat-history','memory/savers','memory/async']},
      {label:'LangChain',collapsed:true,items:['langchain/models','langchain/chains','langchain/agents','langchain/tools','langchain/retrieval','langchain/rag','langchain/uploads','langchain/structured-output','langchain/middleware','langchain/fallbacks']},
      {label:'LangGraph',collapsed:true,items:['langgraph/graphs','langgraph/state','langgraph/routing','langgraph/command','langgraph/send','langgraph/subgraphs','langgraph/functional','workflows','langgraph/context','langgraph/store','langgraph/recovery']},
      {label:'Examples and tutorials',items:['examples','first-chain','first-graph','meridian','support-desk','examples/recipes']},
      {label:'Reference',items:['reference','api-internals','cli','protocol','versions','concepts']},
      {label:'Advanced',collapsed:true,items:['runtime','clients','deployment','production','distributed','benchmarks','operations','testing']},
      {label:'Community',items:[{label:'Contribute to Arvadio',link:'https://github.com/arvadio/arvadio/blob/main/CONTRIBUTING.md'},{label:'Get help',link:'https://github.com/arvadio/arvadio/blob/main/SUPPORT.md'},{label:'Report a problem',link:'https://github.com/arvadio/arvadio/issues/new/choose'}]},
    ]
  })]
})
