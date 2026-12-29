// Build an offline shortlist from local previews. See references/selection.md.
const fs = require('node:fs')
const path = require('node:path')
const [file, output] = process.argv.slice(2)
if (!file || !output || !/\.html?$/i.test(output)) throw Error('node build-board.cjs manifest.json output.html')
const raw = JSON.parse(fs.readFileSync(file,'utf8').replace(/^\uFEFF/,''))
const str = (x,what) => {
  if (typeof x !== 'string' || !x.trim()) throw Error('Missing '+what)
  return x.trim()
}
const key = str(raw.key,'project key'), title = str(raw.title,'title')
const ids = new Set(), shown = new Set()
const items = raw.items.map(i => {
  const id = str(i.id,'id')
  if (!/^[A-Z][A-Z0-9_-]*\d$/.test(id) || ids.has(id)) throw Error('Invalid or duplicate ID '+id)
  ids.add(id)
  const src = str(i.image,id+' preview')
  const type = {'.jpg':'jpeg','.jpeg':'jpeg','.png':'png','.webp':'webp'}[path.extname(src).toLowerCase()]
  if (!type || /^(?:https?:|[\\/]{2})/i.test(src)) throw Error('Expected local jpg, png or webp for '+id)
  const bytes = fs.readFileSync(path.resolve(path.dirname(file),src))
  const link = i.link ? new URL(i.link) : null
  if (link && !['http:','https:'].includes(link.protocol)) throw Error('Bad source URL for '+id)
  return {id,label:str(i.label,id+' label'),note:String(i.note||''),link:link?.href,
    image:'data:image/'+type+';base64,'+bytes.toString('base64')}
})
const groups = raw.groups.map(g => {
  if (!Array.isArray(g.ids) || !g.ids.length || new Set(g.ids).size !== g.ids.length) throw Error('Check IDs in '+g.title)
  for (const id of g.ids) {
    if (!ids.has(id)) throw Error('Unknown ID '+id)
    shown.add(id)
  }
  return {title:str(g.title,'group title'),note:String(g.note||''),ids:g.ids}
})
if (!items.length || ids.size !== shown.size) throw Error('Missing from board '+[...ids].filter(id=>!shown.has(id)))
const html=fs.readFileSync(path.join(__dirname,'../assets/selection.html'),'utf8')
const json=JSON.stringify({key,title,items,groups}).replace(/</g,'\\u003c')
fs.writeFileSync(output,html.replace('__BOARD_JSON__',()=>json),{flag:'wx'})
console.log(items.length+' images / '+groups.length+' groups')
