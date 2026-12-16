// Mirror the private ASGI server's Flight segment aliases on a static-only host.
import { readdir, copyFile, readFile } from 'node:fs/promises'
import { constants } from 'node:fs'
import { join, sep } from 'node:path'

const aliases = new Map()
for (const path of await readdir('out', {recursive:true})) {
  if (!path.endsWith('.txt')) continue
  const parts = path.split(sep)
  const i = parts.findIndex(part => part.startsWith('__next'))
  if (i < 0) continue
  const alias = join('out', ...parts.slice(0,i), parts.slice(i).join('.'))
  if (alias === join('out', path)) continue
  if (aliases.has(alias)) throw new Error('Duplicate Flight route')
  aliases.set(alias, join('out', path))
}

for (const [alias, source] of aliases) {
  if (alias !== source) await copyFile(source, alias, constants.COPYFILE_EXCL)
  if (!(await readFile(alias)).equals(await readFile(source))) throw new Error('Flight export mismatch')
}
// Linux emits flat Flight paths directly. Verify every exported page in either layout.
const pages = (await readdir('out', {recursive:true})).filter(p => p.split(sep).at(-1) === 'index.txt')
if (!pages.includes('index.txt')) throw new Error('Missing root Flight export')
for (const page of pages) {
  const route = page.split(sep).slice(0,-1)
  const name = ['__next', ...route, '__PAGE__.txt'].join('.')
  if (!(await readFile(join('out', ...route, name))).length) throw new Error('Empty Flight page: '+page)
}
console.log('Verified Flight pages:', pages.length, 'aliases:', aliases.size)
