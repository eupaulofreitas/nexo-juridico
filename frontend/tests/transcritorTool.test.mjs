import assert from 'node:assert/strict'
import test from 'node:test'

import { build } from 'esbuild'
import { createElement } from 'react'
import { renderToStaticMarkup } from 'react-dom/server'

const bundle = await build({
  entryPoints: ['src/TranscritorPanel.tsx'],
  bundle: true,
  platform: 'node',
  format: 'esm',
  write: false,
})
const { TranscritorPanel, TRANSCRITOR_OFFICIAL_URL } = await import(
  'data:text/javascript;base64,' + Buffer.from(bundle.outputFiles[0].text).toString('base64')
)

test('TranscritorPanel renders eyebrow 06 FERRAMENTAS and title', () => {
  const html = renderToStaticMarkup(createElement(TranscritorPanel))
  assert.match(html, /06 — FERRAMENTAS/)
  assert.match(html, /Transcritor/)
  assert.match(html, /<em>Judicial\.<\/em>/)
  assert.match(html, /Transcrição de audiências, depoimentos e gravações/)
})

test('TranscritorPanel presents the three objective capabilities', () => {
  const html = renderToStaticMarkup(createElement(TranscritorPanel))
  assert.match(html, /01 — TRANSCRIÇÃO/)
  assert.match(html, /Transcrição de áudio e vídeo com identificação e organização dos falantes\./)
  assert.match(html, /02 — ANÁLISE VISUAL/)
  assert.match(html, /Descrição visual da gravação para registrar compartilhamentos de tela/)
  assert.match(html, /03 — RELATÓRIOS/)
  assert.match(html, /Geração de relatórios estruturados em DOCX e PDF para conferência e uso profissional\./)
})

test('TranscritorPanel displays privacy isolation note', () => {
  const html = renderToStaticMarkup(createElement(TranscritorPanel))
  assert.match(html, /Ambiente privado e isolado por usuário\./)
})

test('TranscritorPanel action button links to official URL in new tab with noopener/noreferrer', () => {
  const html = renderToStaticMarkup(createElement(TranscritorPanel))
  assert.equal(TRANSCRITOR_OFFICIAL_URL, 'https://transcritor-adv-paulo.web.app')
  assert.match(html, /href="https:\/\/transcritor-adv-paulo\.web\.app"/)
  assert.match(html, /target="_blank"/)
  assert.match(html, /rel="noopener noreferrer"/)
  assert.match(html, /Abrir Transcritor Judicial/)
  assert.match(html, /Abre em uma nova aba\./)
  assert.doesNotMatch(html, /<iframe/i)
  assert.doesNotMatch(html, /[?&](token|cookie|uid|email)=/i)
})
