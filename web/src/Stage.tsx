import { useEffect, useLayoutEffect, useMemo, useRef } from 'react'
import { Canvas, useFrame, useThree } from '@react-three/fiber'
import { Environment, Html, Lightformer, MeshReflectorMaterial } from '@react-three/drei'
import * as THREE from 'three'
import { people, type Result } from './sim'

const H = 0.13, coin = new THREE.LatheGeometry(([[0, .012], [.29, .012], [.32, 0], [.4, 0], [.42, .02], [.42, H - .02], [.4, H], [.32, H], [.29, H - .014], [.13, H - .014], [.11, H - .002], [0, H - .002]] as [number, number][]).map(a => new THREE.Vector2(...a)), 36)
const BRASS = new THREE.Color('#e8a020'), STEEL = new THREE.Color('#cfdde2'), HOT = new THREE.Color('#ff1470'), tmp = new THREE.Color(), dummy = new THREE.Object3D()
const calm = matchMedia('(prefers-reduced-motion:reduce)').matches
type V = [number, number, number, number, number]
const frac = (n: number) => n - Math.floor(n)
const KEYS = ['wa', 'ma', 'wd', 'md'] as const
const spots = (narrow: boolean): Record<string, [number, number]> => narrow ? { wa: [-2, 4], ma: [2, 4], wd: [-2, -3.6], md: [2, -3.6] } : { wa: [-6.4, .5], ma: [-2.4, .5], wd: [2.4, .5], md: [6.4, .5] }

function Coins({ result, pick, onPick, narrow, landing }: { result: Result; pick: number | null; onPick: (i: number | null) => void; narrow: boolean; landing: boolean }) {
  const mesh = useRef<THREE.InstancedMesh>(null!), stacks = useRef<Record<string, number[]> | null>(null), start = useRef(0), first = useRef(true)
  const invalidate = useThree(t => t.invalidate)
  const st = useMemo(() => people.map((_, i) => ({ p: [0, 9 + frac(Math.sin(i * 7.7) * 999) * 9, 0, 0, 0] as V, a: [0, 0, 0, 0, 0] as V, b: [0, 0, 0, 0, 0] as V, d: 0, hot: 0, h0: 0, h1: 0 })), [])
  useLayoutEffect(() => {
    const to: V[] = []
    if (landing) {
      stacks.current = null
      people.forEach((_, i) => {
        const u = frac(Math.sin(i * 12.9898) * 43758.5453), v = frac(Math.sin(i * 78.233) * 12543.1), rad = narrow ? 3.1 : 3.9, q = rad * Math.sqrt(u), lift = Math.max(0, 1 - q / rad) * 2.4 * (i % 7) / 6
        to[i] = [(narrow ? 0 : 2.6) + Math.cos(v * 6.283) * q, lift + .02, Math.sin(v * 6.283) * q, lift > .1 ? (u - .5) * .9 : 0, lift > .1 ? (v - .5) * .9 : 0]
      })
    } else {
      const next: Record<string, number[]> = { wa: [], ma: [], wd: [], md: [] }, S = spots(narrow)
      people.forEach((p, i) => next[(p.w ? 'w' : 'm') + (result.ok[i] ? 'a' : 'd')].push(i))
      for (const k of KEYS) {
        const old = new Set(stacks.current?.[k] ?? []), c = result.changed
        next[k] = [...next[k].filter(i => !c[i] && old.has(i)), ...next[k].filter(i => !c[i] && !old.has(i)), ...next[k].filter(i => c[i])]
        next[k].forEach((i, n) => { const s = n % 12, l = Math.floor(n / 12); to[i] = [S[k][0] + (s % 4 - 1.5) * .89 + Math.sin(i * 91.7) * .02, l * H, S[k][1] + (Math.floor(s / 4) - 1) * .89 + Math.cos(i * 47.3) * .02, 0, 0] })
      }
      const fresh = !stacks.current; stacks.current = next
      st.forEach((k, i) => (k.d = calm ? 0 : fresh ? (i % 60) * 9 : result.changed[i] ? 60 + (i % 50) * 7 : 0))
    }
    st.forEach((k, i) => { k.a = [...k.p]; k.a[3] %= Math.PI * 2; k.b = to[i]; k.h0 = k.hot; k.h1 = !landing && result.changed[i] ? 1 : 0; if (landing) k.d = calm ? 0 : (i % 75) * (first.current ? 14 : 5) })
    first.current = false; start.current = performance.now(); invalidate()
  }, [result, landing, narrow])
  useEffect(() => invalidate(), [pick])
  useFrame(() => {
    const now = performance.now(), D = calm ? 1 : 900; let live = false
    st.forEach((k, i) => {
      const t = Math.min(1, Math.max(0, (now - start.current - k.d) / D)); if (t < 1) live = true
      const e = t < .5 ? 4 * t * t * t : 1 - Math.pow(-2 * t + 2, 3) / 2, far = Math.hypot(k.b[0] - k.a[0], k.b[2] - k.a[2])
      for (let j = 0; j < 5; j++) k.p[j] = k.a[j] + (k.b[j] - k.a[j]) * e
      k.p[1] += Math.sin(Math.PI * e) * Math.min(3.2, far * .42); if (far > 1 && t < 1) k.p[3] += Math.PI * 2 * e
      k.hot = k.h0 + (k.h1 - k.h0) * e
      const on = pick === i && !landing
      dummy.position.set(k.p[0], k.p[1], k.p[2] + (on ? 1 : 0)); dummy.rotation.set(k.p[3], 0, k.p[4]); dummy.scale.setScalar(on ? 1.12 : 1); dummy.updateMatrix()
      mesh.current.setMatrixAt(i, dummy.matrix); mesh.current.setColorAt(i, tmp.copy(people[i].w ? BRASS : STEEL).lerp(HOT, k.hot))
    })
    mesh.current.instanceMatrix.needsUpdate = true; if (mesh.current.instanceColor) mesh.current.instanceColor.needsUpdate = true
    if (live) invalidate(); else mesh.current.computeBoundingSphere()
  })
  return <instancedMesh ref={mesh} args={[coin, undefined, 600]} castShadow receiveShadow frustumCulled={false}
    onClick={e => { if (landing) return; e.stopPropagation(); onPick(e.instanceId ?? null) }}
    onPointerOver={() => { if (!landing) document.body.style.cursor = 'pointer' }} onPointerOut={() => (document.body.style.cursor = '')}>
    <meshStandardMaterial metalness={.86} roughness={.27} />
  </instancedMesh>
}
function Rig({ narrow, landing }: { narrow: boolean; landing: boolean }) {
  const { camera, size, invalidate } = useThree(), look = useRef(new THREE.Vector3(0, .5, 0)), ptr = useRef([0, 0]), init = useRef(false)
  useEffect(() => { invalidate(); if (calm || matchMedia('(pointer:coarse)').matches) return; const f = (e: PointerEvent) => { ptr.current = [e.clientX / innerWidth - .5, e.clientY / innerHeight - .5]; invalidate() }; addEventListener('pointermove', f); return () => removeEventListener('pointermove', f) }, [])
  useEffect(() => invalidate(), [size, narrow, landing])
  useFrame(() => {
    const a = size.width / size.height, cam = camera as THREE.PerspectiveCamera; let p: number[], l: number[]
    if (landing) { p = narrow ? [0, 8.5, 16] : [-1, 5.2, 13.5]; l = narrow ? [0, -2.8, 0] : [-1.6, .4, 0] }
    else if (narrow) { const d = Math.max(1, .7 / a); p = [0, 18.5 * d, 16.5 * d]; l = [0, 0, 1.1] }
    else { const d = Math.max(1, 1.72 / a); p = [0, 7.4 * d, 18.6 * d]; l = [0, .1, .4] }
    p = [p[0] + ptr.current[0] * 2.6, p[1] - ptr.current[1] * 1.4, p[2]]
    const q = calm || !init.current ? 1 : .07, t = new THREE.Vector3(...p as [number, number, number]), g = new THREE.Vector3(...l as [number, number, number]); init.current = true
    cam.position.lerp(t, q); look.current.lerp(g, q); cam.lookAt(look.current)
    if (cam.position.distanceTo(t) > .01) invalidate()
  })
  return null
}
export default function Stage({ result, pick, onPick, landing, narrow }: { result: Result; pick: number | null; onPick: (i: number | null) => void; landing: boolean; narrow: boolean }) {
  const S = spots(narrow), n = { wa: result.women, ma: result.men, wd: 300 - result.women, md: 300 - result.men }
  const T = { wa: 'Women approved', ma: 'Men approved', wd: 'Women declined', md: 'Men declined' }
  return <Canvas aria-hidden shadows="percentage" frameloop="demand" dpr={[1, 2]} camera={{ fov: 30, position: [-1, 5.2, 13.5] }} onPointerMissed={() => onPick(null)}>
    <color attach="background" args={['#003f4c']} /><fog attach="fog" args={['#003f4c', narrow ? 36 : 22, narrow ? 60 : 44]} />
    <directionalLight position={[-6, 12, 7]} intensity={2.3} color="#ffffff" castShadow shadow-mapSize={[2048, 2048]} shadow-normalBias={.03}><orthographicCamera attach="shadow-camera" args={[-12, 12, 12, -12, 1, 34]} /></directionalLight>
    <spotLight position={[0, 14, 2]} angle={.7} penumbra={1} intensity={170} color="#8fe6f0" />
    <Environment resolution={128} frames={1}><Lightformer intensity={5} position={[0, 6, -8]} scale={[16, 3, 1]} color="#fff6e4" /><Lightformer intensity={3} position={[-9, 3, 3]} rotation-y={Math.PI / 2} scale={[12, 4, 1]} color="#9fe9f2" /><Lightformer intensity={4} position={[7, 7, 6]} scale={[6, 6, 1]} /></Environment>
    <mesh rotation-x={-Math.PI / 2} position-y={-.005} receiveShadow><planeGeometry args={[90, 90]} />
      {narrow ? <meshStandardMaterial color="#005262" roughness={1} metalness={0} envMapIntensity={.12} /> : <MeshReflectorMaterial resolution={512} mirror={.5} mixStrength={.55} mixBlur={1} blur={[320, 110]} roughness={1} color="#005c6e" metalness={0} envMapIntensity={.12} />}</mesh>
    <Coins {...{ result, pick, onPick, narrow, landing }} /><Rig {...{ narrow, landing }} />
    {!landing && KEYS.map(k => <Html key={k} position={[S[k][0], 0, S[k][1] + (narrow ? 2.55 : 2.9)]} center zIndexRange={[2, 0]} className="tag" style={{ pointerEvents: 'none' }}><b>{n[k]}</b>{T[k]}</Html>)}
  </Canvas>
}
