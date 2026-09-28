import type { Case, ProcessQueryResult } from './api'
import { formatProcessCnj } from './processPresentation'
import { ProcessResults } from './ProcessResults'

type Props = {
  item: Case
  online: boolean
  busy: boolean
  error: string
  result: ProcessQueryResult | null
  onRefresh: () => void
}

export function CaseOfficialPanel({ item, online, busy, error, result, onRefresh }: Props) {
  return <section className="case-official" aria-label="Dados oficiais" aria-busy={busy}>
    <div className="section-heading"><h2>Dados oficiais</h2><span>Consulta manual · sem armazenamento dos resultados</span></div>
    <div className="panel"><span className="detail-label">CONSULTA PROCESSUAL</span>
      {!item.process_number ? <p>Cadastre o número do processo para consultar dados oficiais.</p> : <>
        <p>Processo cadastrado: {formatProcessCnj(item.process_number)}</p>
        <button className="primary" type="button" onClick={onRefresh} disabled={busy || !online}>{busy ? 'Consultando fonte oficial…' : 'Atualizar dados oficiais'}</button>
        <p className="form-note">A consulta usa o número salvo neste caso. Hoje há cobertura para TJMG; outros tribunais são informados sem consulta ao TJMG.</p>
      </>}
      {error && <p className="official-error" role="alert">{error}</p>}
    </div>
    {result && <ProcessResults result={result} />}
  </section>
}
