import { defineConfig } from 'astro/config'
import starlight from '@astrojs/starlight'
export default defineConfig({
 site:'https://arvadio.github.io',base:process.env.SITE_BASE || '/arvadio/',
 integrations:[starlight({
 title:'Arvadio',logo:{src:'./src/assets/logo.png'},favicon:'/logo.png',
 social:[{icon:'github',label:'GitHub',href:'https://github.com/arvadio/arvadio'}],
 customCss:['./src/theme.css'],
 sidebar:[{label:'Start here',items:['quickstart','chat-history','customize']},{label:'Build your app',items:['workflows','deployment','reference','troubleshooting']}]
 })]
})
