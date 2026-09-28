import assert from 'node:assert/strict'
import test from 'node:test'

import { build } from 'esbuild'
import { createElement } from 'react'
import { renderToStaticMarkup } from 'react-dom/server'

const bundle = await build({
  entryPoints: ['src/CaseOfficialPanel.tsx'],
  bundle: true,
  platform: 'node',
  format: 'esm',
  write: false,
})
const { CaseOfficialPanel } = await import(
  `data:text/javascript;base64,${Buffer.from(bundle.outputFiles[0].text).toString('base64')}`
)

const caseItem = {
  id: 'case-1', title: 'Caso sintético', practice_area: 'Cível', client_name: null,
  process_number: '50062591720158130145', created_at: '', updated_at: '',
}

function record(system, identifier) {
  return {
    process_number: '50062591720158130145', official_identifier: identifier,
    official_url: `https://consulta.tjmg.jus.br/pesquisa?registro=${identifier}`,
    source: 'TJMG_UNIFIED', system, instance: 'Primeira Instância',
    case_class: `${system} classe`, subjects: [
      { description: 'Indenização por Dano Moral', principal: true },
      { description: 'Indenização por Dano Material', principal: false },
    ], district: 'Belo Horizonte',
    judicial_body: 'Vara sintética', judge: null, distribution_date: '2024-02-19T00:00:00',
    phase: 'Em andamento', active_parties: ['Parte autora'], passive_parties: ['Parte ré'],
    movements: [{ date: '2026-04-16T10:16:41', description: `${system} movimento`, event: null, additional_info: null }],
    last_movement_date: '2026-04-16T10:16:41', retrieved_at: '2026-09-28T12:00:00Z',
  }
}

function render(overrides = {}) {
  return renderToStaticMarkup(createElement(CaseOfficialPanel, {
    item: caseItem, online: true, busy: false, error: '', result: null,
    onRefresh: () => {}, ...overrides,
  }))
}

test('case with number offers manual action, loading blocks another action, missing number does not', () => {
  const ready = render()
  assert.match(ready, /Atualizar dados oficiais/)
  assert.match(ready, /5006259-17\.2015\.8\.13\.0145/)
  assert.doesNotMatch(ready, /disabled=""/)

  const busy = render({ busy: true })
  assert.match(busy, /Consultando fonte oficial/)
  assert.match(busy, /disabled=""/)
  assert.match(busy, /aria-busy="true"/)

  const missing = render({ item: { ...caseItem, process_number: null } })
  assert.match(missing, /Cadastre o número do processo/)
  assert.doesNotMatch(missing, /<button/)
})

test('case shows every SIAP and PJe record with coverage, provenance and Brazilian dates', () => {
  const html = render({ result: {
    process_number: caseItem.process_number, source: 'TJMG_UNIFIED', status: 'SUCCESS_WITH_RESULTS',
    processes: [record('SIAP', 'SIAP:1'), record('SIAP', 'SIAP:2'), record('PJE', 'PJE:3')],
    coverage: { reported_total: 3, returned_count: 3, systems: ['SIAP', 'PJE'],
      movement_limit_per_process: 20, partial: true, note: 'Histórico parcial da fonte' },
    message: null,
  } })
  assert.equal((html.match(/Ver registro no portal oficial/g) || []).length, 3)
  assert.match(html, /SIAP classe/)
  assert.match(html, /PJE classe/)
  assert.match(html, /SIAP movimento/)
  assert.match(html, /PJE movimento/)
  assert.equal((html.match(/Indenização por Dano Moral — principal/g) || []).length, 3)
  assert.equal((html.match(/Indenização por Dano Material/g) || []).length, 3)
  assert.ok(html.indexOf('Indenização por Dano Moral') < html.indexOf('Indenização por Dano Material'))
  assert.match(html, /Cobertura parcial/)
  assert.match(html, /3 de 3 reportados/)
  assert.match(html, /19\/02\/2024/)
  assert.match(html, /16\/04\/2026 10:16/)
  assert.match(html, /Consulta: 28\/09\/2026/)
  assert.match(html, /href="https:\/\/consulta\.tjmg\.jus\.br\/pesquisa\?registro=PJE:3"/)
})

test('a single subject without principal indicator and an empty subject list render safely', () => {
  const base = {
    process_number: caseItem.process_number, source: 'TJMG_UNIFIED', status: 'SUCCESS_WITH_RESULTS',
    coverage: { reported_total: 2, returned_count: 2, systems: ['SIAP', 'PJE'],
      movement_limit_per_process: 20, partial: false, note: null }, message: null,
  }
  const html = render({ result: { ...base, processes: [
    { ...record('SIAP', 'SIAP:1'), subjects: [{ description: 'Assunto único', principal: null }] },
    { ...record('PJE', 'PJE:2'), subjects: [] },
  ] } })
  assert.equal((html.match(/Assuntos:/g) || []).length, 1)
  assert.match(html, /Assunto único/)
  assert.doesNotMatch(html, /Assunto único — principal/)
})

test('case displays source statuses and request error without implying records exist', () => {
  const base = { process_number: caseItem.process_number, source: 'TJMG_UNIFIED', processes: [],
    coverage: { reported_total: null, returned_count: 0, systems: [],
      movement_limit_per_process: 20, partial: false, note: null }, message: 'Estado da fonte' }
  for (const status of ['PROCESS_NOT_FOUND', 'ACCESS_RESTRICTED', 'UPSTREAM_UNAVAILABLE',
    'UPSTREAM_CHANGED', 'RATE_LIMITED', 'ANTI_AUTOMATION_CHALLENGE', 'INVALID_QUERY']) {
    const html = render({ result: { ...base, status } })
    assert.match(html, /Estado da fonte/)
    assert.doesNotMatch(html, /Ver registro no portal oficial/)
  }
  const otherCourt = render({ result: { ...base, source: 'NEXO', status: 'SOURCE_NOT_AVAILABLE' } })
  assert.match(otherCourt, /Fonte ainda não disponível/)
  assert.doesNotMatch(otherCourt, /Abrir consulta oficial/)
  assert.match(render({ error: 'Falha de rede' }), /role="alert"[^>]*>Falha de rede/)
})
