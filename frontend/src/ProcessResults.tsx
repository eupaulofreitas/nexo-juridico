import type { ProcessQueryResult } from './api'
import { formatProcessCnj, formatProcessDate } from './processPresentation'

const labels: Record<string, string> = {
  SUCCESS_WITH_RESULTS: 'Registros públicos encontrados',
  PROCESS_NOT_FOUND: 'Nenhum registro público retornado',
  ACCESS_RESTRICTED: 'Acesso restrito',
  UPSTREAM_UNAVAILABLE: 'Fonte temporariamente indisponível',
  UPSTREAM_CHANGED: 'Resposta da fonte alterada',
  RATE_LIMITED: 'Limite de consultas da fonte',
  ANTI_AUTOMATION_CHALLENGE: 'Verificação exigida pelo portal',
  INVALID_QUERY: 'Número CNJ inválido',
  SOURCE_NOT_AVAILABLE: 'Fonte ainda não disponível',
  NO_PROCESS_NUMBER: 'Número não cadastrado',
}

function retrievedAt(value: string): string {
  const parsed = new Date(value)
  if (Number.isNaN(parsed.getTime())) return value
  return new Intl.DateTimeFormat('pt-BR', {
    day: '2-digit', month: '2-digit', year: 'numeric', hour: '2-digit', minute: '2-digit',
  }).format(parsed)
}

export function ProcessResults({ result }: { result: ProcessQueryResult }) {
  return <div className="results" aria-live="polite">
    <div className="source-state panel"><span className="detail-label">{result.source === 'TJMG_UNIFIED' ? 'TJMG · CONSULTA PROCESSUAL UNIFICADA' : 'CONSULTA PROCESSUAL'}</span>
      <strong>{labels[result.status] || result.status}</strong>
      {result.message && <p>{result.message}</p>}
      {result.coverage.note && <p>{result.coverage.note}</p>}
      {result.status === 'SUCCESS_WITH_RESULTS' && <p>Registros públicos exibidos: {result.coverage.returned_count}{result.coverage.reported_total !== null ? ` de ${result.coverage.reported_total} reportados` : ''}. Sistemas: {result.coverage.systems.join(', ') || 'não informados'}.</p>}
      {result.coverage.partial && <p><strong>Cobertura parcial.</strong> Consulte o portal oficial para o histórico completo.</p>}
      {result.source === 'TJMG_UNIFIED' && <a href="https://consulta.tjmg.jus.br/pesquisa" target="_blank" rel="noreferrer">Abrir consulta oficial ↗</a>}
    </div>
    {result.processes.map(item => <article className="decision panel" key={item.official_identifier}>
      <span className="detail-label">{item.source === 'TJMG_UNIFIED' ? 'TJMG' : item.source} · {item.system} · {item.instance || 'Instância não informada'}</span>
      <h3>{item.case_class || 'Classe não informada'}</h3>
      <div className="decision-meta"><span>CNJ: {formatProcessCnj(item.process_number)}</span><span>Órgão: {item.judicial_body || 'Não informado'}</span><span>Comarca: {item.district || 'Não informada'}</span><span>Fase: {item.phase || 'Não informada'}</span>
        {item.distribution_date && <span>Distribuição: {formatProcessDate(item.distribution_date)}</span>}
        <span>Consulta: {retrievedAt(item.retrieved_at)}</span></div>
      {item.subjects.length > 0 && <p><strong>Assuntos:</strong> {item.subjects.map((subject, index) => <span key={`${subject.description}-${index}`}>{index > 0 ? '; ' : ' '}{subject.description}{subject.principal === true ? ' — principal' : ''}</span>)}</p>}
      {item.active_parties.length > 0 && <p><strong>Polo ativo:</strong> {item.active_parties.join('; ')}</p>}
      {item.passive_parties.length > 0 && <p><strong>Polo passivo:</strong> {item.passive_parties.join('; ')}</p>}
      <div className="section-heading"><h2>Movimentações recentes</h2><span>{item.movements.length}</span></div>
      {item.movements.length === 0 ? <p>Sem movimentações públicas retornadas.</p> : <ol className="process-movements">{item.movements.map((move, index) => <li key={`${item.official_identifier}-${index}`}><time>{formatProcessDate(move.date)}</time><span>{move.description}{move.additional_info ? ` — ${move.additional_info}` : ''}</span></li>)}</ol>}
      <a href={item.official_url} target="_blank" rel="noreferrer">Ver registro no portal oficial ↗</a>
    </article>)}
  </div>
}
