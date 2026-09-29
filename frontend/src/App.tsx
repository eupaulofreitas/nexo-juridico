import { useCallback, useEffect, useState, type FormEvent } from 'react'
import { api, type Capabilities, type Case, type Message, type SearchResult, type ProcessQueryResult } from './api'
import { formatProcessCnj } from './processPresentation'
import { ProcessResults } from './ProcessResults'
import { CaseOfficialPanel } from './CaseOfficialPanel'
import { TranscritorPanel } from './TranscritorPanel'

function MicIcon() {
  return (
    <svg
      width="13"
      height="13"
      viewBox="0 0 24 24"
      fill="none"
      stroke="currentColor"
      strokeWidth="2"
      strokeLinecap="round"
      strokeLinejoin="round"
      aria-hidden="true"
      style={{ display: 'inline-block', verticalAlign: '-1px', marginRight: '8px', opacity: 0.85 }}
    >
      <path d="M12 2a3 3 0 0 0-3 3v7a3 3 0 0 0 6 0V5a3 3 0 0 0-3-3Z" />
      <path d="M19 10v2a7 7 0 0 1-14 0v-2" />
      <line x1="12" y1="19" x2="12" y2="22" />
      <line x1="8" y1="22" x2="16" y2="22" />
    </svg>
  )
}

type Page = 'home' | 'cases' | 'advisors' | 'search' | 'processes' | 'transcritor'
const workspaceNav: { id: Page; label: string; number: string }[] = [
  { id: 'home', label: 'Início', number: '01' },
  { id: 'cases', label: 'Casos', number: '02' },
  { id: 'advisors', label: 'Assessores', number: '03' },
  { id: 'search', label: 'Pesquisa Jurídica', number: '04' },
  { id: 'processes', label: 'Consulta Processual', number: '05' },
]
const toolsNav: { id: Page; label: string; number: string }[] = [
  { id: 'transcritor', label: 'Transcritor Judicial', number: '06' },
]
const allNav = [...workspaceNav, ...toolsNav]

function getInitialPage(): Page {
  if (typeof window === 'undefined') return 'home'
  const path = window.location.pathname.replace(/\/$/, '')
  if (path === '/transcritor') return 'transcritor'
  return 'home'
}
const blank = { title: '', practice_area: 'Cível', client_name: '', process_number: '' }
const sourceSets: Record<string, string[]> = {
  ALL: ['STJ', 'TRF4'], STJ_TJSP: ['STJ', 'TJSP'], TRF4_TJSP: ['TRF4', 'TJSP'],
  ALL_THREE: ['STJ', 'TRF4', 'TJSP'],
}
const sourceOptions = [
  { value: 'ALL', label: 'STJ + TRF4' },
  { value: 'STJ_TJSP', label: 'STJ + TJSP' },
  { value: 'TRF4_TJSP', label: 'TRF4 + TJSP' },
  { value: 'ALL_THREE', label: 'STJ + TRF4 + TJSP' },
]

function date(value: string) {
  return new Intl.DateTimeFormat('pt-BR', { day: '2-digit', month: 'short', year: 'numeric' }).format(new Date(value))
}

function statusLabel(status: string) {
  const labels: Record<string, string> = {
    SUCCESS_WITH_RESULTS: 'Resultados encontrados', SUCCESS_EMPTY: 'Nenhum resultado nesta consulta',
    UPSTREAM_UNAVAILABLE: 'Fonte temporariamente indisponível',
    UPSTREAM_CHANGED: 'Consulta não validada pela fonte', RATE_LIMITED: 'Limite de consultas da fonte',
    ANTI_AUTOMATION_CHALLENGE: 'Verificação exigida pelo portal', INVALID_QUERY: 'Consulta inválida',
    NO_COVERAGE: 'Sem arquivo elegível para estes filtros',
  }
  return labels[status] || status
}

export default function App() {
  const [page, setPage] = useState<Page>(getInitialPage)

  function navigate(targetPage: Page) {
    setPage(targetPage)
    if (typeof window !== 'undefined') {
      const nextPath = targetPage === 'transcritor' ? '/transcritor' : '/'
      if (window.location.pathname !== nextPath) {
        window.history.pushState({ page: targetPage }, '', nextPath)
      }
    }
  }

  useEffect(() => {
    const onPopState = () => {
      const path = window.location.pathname.replace(/\/$/, '')
      setPage(path === '/transcritor' ? 'transcritor' : 'home')
    }
    window.addEventListener('popstate', onPopState)
    return () => window.removeEventListener('popstate', onPopState)
  }, [])
  const [cases, setCases] = useState<Case[]>([])
  const [selected, setSelected] = useState<Case | null>(null)
  const [capabilities, setCapabilities] = useState<Capabilities | null>(null)
  const [backend, setBackend] = useState<'online' | 'offline'>('offline')
  const [error, setError] = useState('')
  const [form, setForm] = useState(blank)
  const [editing, setEditing] = useState(false)
  const [showForm, setShowForm] = useState(false)
  const [busy, setBusy] = useState(false)
  const [messages, setMessages] = useState<Message[]>([])
  const [draft, setDraft] = useState('')
  const [query, setQuery] = useState('')
  const [source, setSource] = useState('STJ')
  const selectedSources = sourceSets[source] || [source]
  const includesSTJ = selectedSources.includes('STJ')
  const [results, setResults] = useState<SearchResult | null>(null)
  const [dateFrom, setDateFrom] = useState('')
  const [dateTo, setDateTo] = useState('')
  const [stjBodies, setStjBodies] = useState<string[]>([])
  const [selectedBodies, setSelectedBodies] = useState<string[]>([])
  const [stjCatalogState, setStjCatalogState] = useState<'idle' | 'loading' | 'loaded' | 'error'>('idle')
  const [downloadingId, setDownloadingId] = useState<string | null>(null)
  const [processNumber, setProcessNumber] = useState('')
  const [processResult, setProcessResult] = useState<ProcessQueryResult | null>(null)
  const [officialResult, setOfficialResult] = useState<{ caseId: string; result: ProcessQueryResult } | null>(null)
  const [officialBusy, setOfficialBusy] = useState(false)
  const [officialError, setOfficialError] = useState<{ caseId: string; message: string } | null>(null)

  const reload = useCallback(async () => {
    try {
      const [health, caps, items] = await Promise.all([api.health(), api.capabilities(), api.cases()])
      setBackend(health.status === 'ok' ? 'online' : 'offline')
      setCapabilities(caps)
      setCases(items)
      setError('')
    } catch {
      setBackend('offline')
      setError('Não foi possível conectar ao servidor local. Confira se o backend está em execução.')
    }
  }, [])

  useEffect(() => { void reload() }, [reload])
  useEffect(() => {
    if (selected && page === 'advisors') {
      void api.conversation(selected.id).then(setMessages).catch(() => setMessages([]))
    }
  }, [selected, page])
  useEffect(() => {
    if (page === 'search' && includesSTJ && stjCatalogState === 'idle') {
      setStjCatalogState('loading')
      void api.stjCourtBodies().then(data => {
        setStjBodies(data.court_bodies)
        setStjCatalogState('loaded')
      }).catch(() => setStjCatalogState('error'))
    }
  }, [page, includesSTJ, stjCatalogState])

  function openCase(item: Case) {
    setSelected(item)
    setOfficialResult(null)
    setOfficialError(null)
    setForm({ title: item.title, practice_area: item.practice_area,
      client_name: item.client_name || '', process_number: item.process_number || '' })
    setEditing(false)
    navigate('cases')
  }

  async function saveCase(event: FormEvent) {
    event.preventDefault()
    setBusy(true)
    setError('')
    try {
      const body = { ...form, client_name: form.client_name || null,
        process_number: form.process_number || null }
      const item = editing && selected
        ? await api.updateCase(selected.id, body)
        : await api.createCase(body)
      await reload()
      openCase(item)
      setShowForm(false)
    } catch (exc) { setError((exc as Error).message) }
    finally { setBusy(false) }
  }

  async function sendMessage(event: FormEvent) {
    event.preventDefault()
    if (!selected || !draft.trim()) return
    setBusy(true); setError('')
    try {
      const added = await api.send(selected.id, draft.trim())
      setMessages(previous => [...previous, ...added])
      setDraft('')
    } catch (exc) { setError((exc as Error).message) }
    finally { setBusy(false) }
  }

  async function runSearch(event: FormEvent) {
    event.preventDefault()
    if (includesSTJ && dateFrom && dateTo && dateFrom > dateTo) {
      setError('A data inicial deve ser anterior ou igual à data final.')
      return
    }
    setBusy(true); setError(''); setResults(null)
    try { setResults(await api.search(
      query.trim(), selectedSources,
      includesSTJ ? {
        date_from: dateFrom || null, date_to: dateTo || null, court_bodies: selectedBodies,
      } : undefined,
    )) }
    catch (exc) { setError((exc as Error).message) }
    finally { setBusy(false) }
  }

  async function downloadPdf(exportId: string) {
    setDownloadingId(exportId); setError('')
    try { await api.downloadDecisionPdf(exportId) }
    catch (exc) { setError((exc as Error).message) }
    finally { setDownloadingId(null) }
  }

  async function runProcessQuery(event: FormEvent) {
    event.preventDefault()
    setBusy(true); setError(''); setProcessResult(null)
    try { setProcessResult(await api.queryTJMGProcess(processNumber.trim())) }
    catch (exc) { setError((exc as Error).message) }
    finally { setBusy(false) }
  }

  async function refreshCaseProcess(item: Case) {
    if (!item.process_number || officialBusy) return
    setOfficialBusy(true); setOfficialError(null); setOfficialResult(null)
    try { setOfficialResult({ caseId: item.id, result: await api.refreshCaseProcessData(item.id) }) }
    catch (exc) { setOfficialError({ caseId: item.id, message: (exc as Error).message }) }
    finally { setOfficialBusy(false) }
  }

  return <div className="app-shell">
    <aside className="sidebar">
      <button className="brand" onClick={() => navigate('home')} aria-label="Nexo Jurídico, início">
        <span className="brand-mark">N<span>·</span></span>
        <span><strong>NEXO</strong><small>JURÍDICO</small></span>
      </button>
      <div className="nav-heading">ESPAÇO DE TRABALHO</div>
      <nav aria-label="Navegação principal">
        {workspaceNav.map(item => <button key={item.id} className={`nav-item ${page === item.id ? 'active' : ''}`}
          onClick={() => navigate(item.id)}><span>{item.label}</span><small>{item.number}</small></button>)}
        <div className="nav-heading nav-heading-tools">FERRAMENTAS</div>
        {toolsNav.map(item => <button key={item.id} className={`nav-item ${page === item.id ? 'active' : ''}`}
          onClick={() => navigate(item.id)}><span><MicIcon />{item.label}</span><small>{item.number}</small></button>)}
      </nav>
      <div className="sidebar-bottom"><span className={`status-dot ${backend}`} />
        <span>Servidor {backend === 'online' ? 'conectado' : 'desconectado'}</span></div>
    </aside>

    <main className="content">
      <header className="topbar"><span>WORKSPACE PESSOAL <span className="topbar-slash">/</span> {allNav.find(x => x.id === page)?.label.toUpperCase()}</span>
        <span className="topbar-right">AMBIENTE LOCAL <span className="topbar-square" /></span></header>
      {error && <div className="alert" role="alert">{error}<button onClick={() => setError('')} aria-label="Fechar aviso">×</button></div>}

      {page === 'home' && <section className="page">
        <div className="eyebrow">VISÃO GERAL <span className="line" /></div>
        <h1>Bom trabalho começa<br /><em>com clareza.</em></h1>
        <p className="intro">Seus casos, pesquisa e assessoria jurídica em um único espaço de trabalho.</p>
        <div className="metrics">
          <div className="metric"><span>CASOS ATIVOS</span><strong>{cases.length.toString().padStart(2, '0')}</strong><small>Casos no workspace</small></div>
          <div className="metric"><span>STATUS DO SISTEMA</span><strong className="metric-word">{backend === 'online' ? 'Ativo' : 'Offline'}</strong><small>Servidor local</small></div>
          <div className="metric"><span>FONTES DISPONÍVEIS</span><strong className="metric-word">{capabilities?.sources.join(', ') || '—'}</strong><small>Consulte a cobertura de cada fonte</small></div>
        </div>
        <div className="section-heading"><h2>Acesso rápido</h2><span>01 / 03</span></div>
        <div className="quick-grid">
          <button className="quick-card" onClick={() => navigate('advisors')}><span className="quick-number">01 — ASSESSORIA</span><strong>Assessor Cível</strong><p>Converse sobre um caso com orientações jurídicas configuradas.</p><span className="arrow">↗</span></button>
          <button className="quick-card" onClick={() => navigate('search')}><span className="quick-number">02 — INVESTIGAÇÃO</span><strong>Pesquisa Jurídica</strong><p>Consulte fontes oficiais e acompanhe o estado de cada busca.</p><span className="arrow">↗</span></button>
          <button className="quick-card" onClick={() => navigate('processes')}><span className="quick-number">03 — PROCESSOS</span><strong>Consulta Processual</strong><p>Consulte dados públicos de um processo do TJMG por número CNJ.</p><span className="arrow">↗</span></button>
        </div>
      </section>}

      {page === 'cases' && <section className="page">
        <div className="eyebrow">ORGANIZAÇÃO <span className="line" /></div>
        <div className="heading-row"><div><h1>Casos<span className="period">.</span></h1><p className="intro">Informações essenciais e histórico de cada trabalho.</p></div>
          <button className="primary" onClick={() => { setForm(blank); setEditing(false); setShowForm(true) }}>+ Novo caso</button></div>
        {showForm && <form className="panel case-form" onSubmit={saveCase}>
          <div className="section-heading"><h2>{editing ? 'Editar caso' : 'Novo caso'}</h2><button type="button" className="text-button" onClick={() => setShowForm(false)}>Cancelar</button></div>
          <div className="form-grid"><label>Título do caso<input required maxLength={200} value={form.title} onChange={e => setForm({ ...form, title: e.target.value })} placeholder="Ex.: Responsabilidade civil" /></label>
            <label>Área de atuação<input required maxLength={200} value={form.practice_area} onChange={e => setForm({ ...form, practice_area: e.target.value })} /></label>
            <label>Cliente <span className="optional">opcional</span><input maxLength={200} value={form.client_name} onChange={e => setForm({ ...form, client_name: e.target.value })} /></label>
            <label>Número do processo <span className="optional">opcional</span><input maxLength={200} value={form.process_number} onChange={e => setForm({ ...form, process_number: e.target.value })} /></label></div>
          <button className="primary" disabled={busy}>{busy ? 'Salvando…' : 'Salvar caso'}</button>
        </form>}
        <div className="case-layout">
          <div className="panel case-list"><div className="section-heading"><h2>Todos os casos</h2><span>{cases.length} {cases.length === 1 ? 'registro' : 'registros'}</span></div>
            {cases.length === 0 ? <div className="empty">Nenhum caso cadastrado.<br />Comece criando seu primeiro caso.</div> : cases.map(item =>
              <button key={item.id} className={`case-row ${selected?.id === item.id ? 'selected' : ''}`} onClick={() => openCase(item)}>
                <span><strong>{item.title}</strong><small>{item.practice_area} · Atualizado em {date(item.updated_at)}</small></span><span>→</span></button>)}</div>
          <div className="panel case-detail">{selected ? <><div className="detail-label">CASO ATUAL</div><h2>{selected.title}</h2>
            <dl><div><dt>Área</dt><dd>{selected.practice_area}</dd></div><div><dt>Cliente</dt><dd>{selected.client_name || 'Não informado'}</dd></div>
              <div><dt>Processo</dt><dd>{selected.process_number ? formatProcessCnj(selected.process_number) : 'Não informado'}</dd></div><div><dt>Criado em</dt><dd>{date(selected.created_at)}</dd></div></dl>
            <div className="detail-actions"><button className="secondary" onClick={() => { setEditing(true); setShowForm(true) }}>Editar dados</button>
              <button className="secondary" onClick={() => navigate('advisors')}>Abrir assessor →</button></div></> : <div className="empty">Selecione um caso para ver os detalhes.</div>}</div>
        </div>
        {selected && <CaseOfficialPanel item={selected} online={backend === 'online'} busy={officialBusy}
          error={officialError?.caseId === selected.id ? officialError.message : ''}
          result={officialResult?.caseId === selected.id ? officialResult.result : null}
          onRefresh={() => void refreshCaseProcess(selected)} />}
      </section>}

      {page === 'advisors' && <section className="page">
        <div className="eyebrow">ASSESSORIA <span className="line" /></div><h1>Assessores<span className="period">.</span></h1>
        <p className="intro">Orientação vinculada ao contexto de cada caso.</p>
        <div className="advisor-header panel"><div><span className="detail-label">ASSESSOR DISPONÍVEL</span><h2>Assessor Cível</h2><p>Orientações baseadas nas regras jurídicas do workspace.</p></div>
          <span className={`badge ${capabilities?.advisor === 'READY' ? 'ready' : ''}`}>{capabilities?.advisor === 'READY' ? 'Ativo' : 'Configuração necessária'}</span></div>
        {capabilities?.advisor !== 'READY' && <div className="notice">O assessor estará ativo após configurar <code>OPENAI_API_KEY</code> no ambiente do backend. Casos e pesquisa continuam disponíveis.</div>}
        <div className="advisor-layout"><div className="panel"><div className="section-heading"><h2>Caso atual</h2></div>
          {cases.length === 0 ? <p className="muted">Crie um caso para conversar com o assessor.</p> : <select aria-label="Selecione o caso" value={selected?.id || ''} onChange={e => setSelected(cases.find(x => x.id === e.target.value) || null)}>
            <option value="">Selecione um caso</option>{cases.map(item => <option key={item.id} value={item.id}>{item.title}</option>)}</select>}
          {selected && <p className="case-context">{selected.practice_area} · {selected.process_number || 'Sem número de processo'}</p>}</div>
          <div className="panel conversation"><div className="section-heading"><h2>Histórico</h2><span>{messages.length} mensagens</span></div>
            <div className="message-list">{messages.length === 0 ? <div className="empty">A conversa deste caso ainda não começou.</div> : messages.map(message => <div className={`message ${message.role}`} key={message.id}>
              <span>{message.role === 'user' ? 'VOCÊ' : 'ASSESSOR CÍVEL'}</span><p>{message.content}</p>
              {message.role === 'assistant' && <small>Ferramentas utilizadas: {message.tools_used.length ? message.tools_used.join(', ') : 'Nenhuma'}</small>}</div>)}</div>
            <form onSubmit={sendMessage}><label htmlFor="advisor-draft">Mensagem</label><textarea id="advisor-draft" value={draft} onChange={e => setDraft(e.target.value)} maxLength={12000} placeholder="Descreva a questão jurídica do caso…" disabled={!selected || capabilities?.advisor !== 'READY'} />
              <button className="primary" disabled={busy || !selected || capabilities?.advisor !== 'READY' || !draft.trim()}>{busy ? 'Enviando…' : 'Enviar mensagem'}</button></form></div></div>
      </section>}

      {page === 'processes' && <section className="page">
        <div className="eyebrow">TJMG · FONTE OFICIAL <span className="line" /></div>
        <h1>Consulta<br /><em>Processual.</em></h1>
        <p className="intro">Consulta pública sob demanda pelo número CNJ. Os registros do mesmo processo podem aparecer em sistemas ou instâncias diferentes.</p>
        <form className="panel search-form" onSubmit={runProcessQuery}>
          <label htmlFor="process-number">Número CNJ do TJMG</label>
          <div className="search-input-row"><input id="process-number" required maxLength={32} value={processNumber} onChange={e => setProcessNumber(e.target.value)} placeholder="0000000-00.0000.8.13.0000" />
            <button className="primary" disabled={busy || backend !== 'online'}>{busy ? 'Consultando…' : 'Consultar →'}</button></div>
          <p className="form-note">Fonte: Consulta Processual Unificada do TJMG. Até 5 registros e 20 movimentações por registro. Não inclui documentos nem casos protegidos.</p>
        </form>
        {processResult && <ProcessResults result={processResult} />}
      </section>}

      {page === 'search' && <section className="page">
        <div className="eyebrow">FONTES OFICIAIS <span className="line" /></div><h1>Pesquisa<br /><em>Jurídica.</em></h1>
        <p className="intro">Resultados recuperados sob demanda, com origem e disponibilidade explícitas.</p>
        <form className="panel search-form" onSubmit={runSearch}><label htmlFor="search-query">Termos da pesquisa</label>
          <div className="search-input-row"><input id="search-query" required minLength={2} maxLength={300} value={query} onChange={e => setQuery(e.target.value)} placeholder="Digite a tese, assunto ou expressão…" />
            <button className="primary" disabled={busy || backend !== 'online'}>{busy ? 'Pesquisando…' : 'Pesquisar →'}</button></div>
          <label htmlFor="search-source">Fonte</label><select id="search-source" value={source} onChange={e => setSource(e.target.value)}>{(capabilities?.sources || ['STJ']).map(item => <option key={item} value={item}>{item}</option>)}{sourceOptions.filter(option => sourceSets[option.value].every(item => capabilities?.sources.includes(item))).map(option => <option key={option.value} value={option.value}>{option.label}</option>)}</select>
          {selectedSources.map(item => capabilities?.source_details?.[item] && <p className="form-note" key={item}>{item}: {capabilities.source_details[item]}</p>)}
          {includesSTJ && <div className="stj-filters">
            <div className="form-grid"><label htmlFor="stj-date-from">STJ · Julgamento de<input id="stj-date-from" type="date" value={dateFrom} onChange={e => setDateFrom(e.target.value)} /></label>
              <label htmlFor="stj-date-to">Até<input id="stj-date-to" type="date" value={dateTo} onChange={e => setDateTo(e.target.value)} /></label></div>
            <p className="form-note">O mês do arquivo seleciona candidatos; as datas filtram o julgamento, com publicação como fallback. Sem período, usa-se o arquivo mensal mais recente.</p>
            <div className="detail-label">Órgãos do STJ</div>
            <label className="court-body-option"><input type="checkbox" checked={selectedBodies.length === 0} onChange={() => setSelectedBodies([])} />Todos disponíveis dentro dos limites</label>
            {stjCatalogState === 'loading' && <p className="form-note">Consultando órgãos no catálogo oficial…</p>}
            {stjCatalogState === 'error' && <p className="form-note">Catálogo de órgãos indisponível. A busca geral ainda pode ser tentada. <button type="button" onClick={() => setStjCatalogState('idle')}>Tentar novamente</button></p>}
            <div className="court-body-list">{stjBodies.map(body => <label className="court-body-option" key={body}><input type="checkbox" checked={selectedBodies.includes(body)} onChange={e => setSelectedBodies(previous => e.target.checked ? [...previous, body] : previous.filter(item => item !== body))} />{body}</label>)}</div>
          </div>}
          <p className="form-note">Uma busca vazia não comprova ausência de precedentes. Confira também o portal da fonte.</p></form>
        {results && <div className="results"><div className="section-heading"><h2>Resposta da pesquisa</h2><span>{results.decisions.length} resultados</span></div>
          {results.sources.map(item => <div className="source-state panel" key={item.source}><span className="detail-label">{item.source} · FONTE OFICIAL</span><strong>{statusLabel(item.status)}</strong><p>{item.message || 'Consulta concluída.'}</p>
            {item.status !== 'SUCCESS_WITH_RESULTS' && <a href={item.source === 'STJ' ? 'https://dadosabertos.web.stj.jus.br/dataset/' : item.source === 'TJSP' ? 'https://eproc1g.tjsp.jus.br/eproc/externo_controlador.php?acao=jurisprudencia@jurisprudencia/pesquisar' : 'https://eproc-jur.trf4.jus.br/eproc2trf4/externo_controlador.php?acao=jurisprudencia@jurisprudencia/pesquisar'} target="_blank" rel="noreferrer">Abrir portal oficial ↗</a>}</div>)}
          {results.decisions.map((item, index) => <article className="decision panel" key={`${item.source}-${index}`}><span className="detail-label">DADOS DA FONTE OFICIAL · {item.source}</span>
            <h3>{item.process_number || item.decision_type || 'Decisão'}</h3><div className="decision-meta"><span>Tribunal: {item.court || 'Não informado'}</span><span>ID na fonte: {item.official_identifier || 'Não informado'}</span><span>Classe: {item.case_class || 'Não informada'}</span><span>Tipo: {item.decision_type || 'Não informado'}</span><span>Relator: {item.rapporteur || 'Não informado'}</span><span>Órgão: {item.chamber || 'Não informado'}</span><span>Julgamento: {item.judgment_date || 'Não informado'}</span><span>Publicação: {item.publication_date || 'Não informada'}</span><span>Recuperado: {date(item.retrieved_at)}</span></div>
            <p>{item.summary || 'Ementa não disponível.'}</p>{item.source === 'STJ' ? <div className="stj-decision-actions">
              {item.export_id ? <button type="button" className="primary" disabled={downloadingId !== null} onClick={() => void downloadPdf(item.export_id!)}>{downloadingId === item.export_id ? 'Preparando PDF…' : 'Baixar PDF com informações da decisão'}</button> : <p className="pdf-note">PDF indisponível para este resultado. Consulte a fonte oficial.</p>}
              <p className="pdf-note">Gerado pelo Nexo a partir dos dados oficiais disponibilizados pelo STJ.</p>
              {item.official_url && <><a href={item.official_url} target="_blank" rel="noreferrer">Ver fonte oficial ↗</a><p className="pdf-note">Arquivo estruturado disponibilizado pelo STJ.</p></>}
            </div> : <>{item.official_url && item.official_url !== item.full_text_url && <a href={item.official_url} target="_blank" rel="noreferrer">Ver fonte oficial ↗</a>}{item.full_text_url && <a href={item.full_text_url} target="_blank" rel="noreferrer">Abrir inteiro teor oficial ↗</a>}{!item.official_url && item.process_url && <a href={item.process_url} target="_blank" rel="noreferrer">Ver fonte oficial ↗</a>}{item.official_url && item.process_url && <a href={item.process_url} target="_blank" rel="noreferrer">Consultar processo ↗</a>}</>}</article>)}
          <div className="analysis-note">ANÁLISE POR IA · Não realizada nesta pesquisa.</div></div>}
      </section>}

      {page === 'transcritor' && <TranscritorPanel />}
      <footer>© NEXO JURÍDICO <span>USO LOCAL · PESQUISA SOB DEMANDA</span></footer>
    </main>
  </div>
}
