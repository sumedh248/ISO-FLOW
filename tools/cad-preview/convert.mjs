import {LibreDwg} from '@mlightcad/libredwg-web'
import {fileURLToPath} from 'node:url'
import fs from 'node:fs'
const [input,output]=process.argv.slice(2)
if(!input || !output || !/\.dwg$/i.test(input) || !/\.dxf$/i.test(output)) throw Error('Expected INPUT.dwg OUTPUT.dxf')
const lib=await LibreDwg.create(fileURLToPath(new URL('./node_modules/@mlightcad/libredwg-web/wasm/',import.meta.url)))
const data=lib.dwg_write_dxf(fs.readFileSync(input))
if(!data?.length) throw Error('DXF conversion failed')
fs.writeFileSync(output,data,{flag:'wx'})
