// Isolated synthetic JPEG benchmark. No HTTP, uploads, moderation decisions or app imports.
const tf = require('@tensorflow/tfjs')
const nsfw = require('nsfwjs')
const jpeg = require('jpeg-js')
const fs = require('node:fs')

async function run() {
  await tf.setBackend('cpu')
  const model = await nsfw.load('MobileNetV2')
  const files = process.argv.slice(2).map(path => fs.readFileSync(path))
  if (!files.length) throw new Error('Pass synthetic JPEG fixtures')
  async function probe(bytes) {
    const {data,width,height} = jpeg.decode(bytes,{useTArray:true, formatAsRGBA:false})
    const tensor = tf.tensor3d(data,[height,width,3],'int32')
    try { return [width,height,(await model.classify(tensor))[0]] }
    finally { tensor.dispose() }
  }
  for (const bytes of files) console.log(await probe(bytes))
  const initial = tf.memory().numTensors
  const start = process.cpuUsage()
  const elapsed = performance.now()
  const n = files.length * 5
  for (let i=0;i<n;i++) await probe(files[i%files.length])
  const cpu = process.cpuUsage(start)
  console.log({n, cpu_ms:(cpu.user+cpu.system)/1000/n, wall_ms:(performance.now()-elapsed)/n,
    peak_MiB:process.resourceUsage().maxRSS/1024, initial, live_tensors:tf.memory().numTensors})
}
run().catch(err => {console.error(err); process.exitCode=1})
