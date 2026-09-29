export const TRANSCRITOR_OFFICIAL_URL = 'https://transcritor-adv-paulo.web.app'

export function TranscritorPanel() {
  return (
    <section className="page transcritor-page" aria-label="Módulo Transcritor Judicial">
      <div className="eyebrow">
        06 — FERRAMENTAS <span className="line" />
      </div>

      <h1>
        Transcritor<br />
        <em>Judicial.</em>
      </h1>

      <p className="intro">
        Transcrição de audiências, depoimentos e gravações com identificação de
        falantes e descrição visual por inteligência artificial.
      </p>

      <div className="panel tool-hero-panel">
        <div className="tool-hero-content">
          <div className="detail-label">FERRAMENTA EXTERNA HOMOLOGADA</div>
          <h2>Ambiente de Transcrição e Diarização</h2>
          <p className="tool-hero-desc">
            Ferramenta especializada para transcrição de audiências e depoimentos em áudio e vídeo,
            organização técnica de interlocutores e geração de peças documentais prontas para uso profissional.
          </p>
          <div className="tool-privacy-inline">
            <span className="badge ready">ISOLAMENTO</span>
            <span className="tool-privacy-text">Ambiente privado e isolado por usuário.</span>
          </div>
        </div>

        <div className="tool-hero-cta">
          <a
            href={TRANSCRITOR_OFFICIAL_URL}
            target="_blank"
            rel="noopener noreferrer"
            className="primary tool-cta-button"
            aria-label="Abrir Transcritor Judicial em nova aba"
          >
            Abrir Transcritor Judicial <span className="tool-arrow">↗</span>
          </a>
          <span className="tool-cta-note">Abre em uma nova aba.</span>
        </div>
      </div>

      <div className="section-heading">
        <h2>Capacidades da ferramenta</h2>
        <span>01 / 03</span>
      </div>

      <div className="capabilities-grid">
        <article className="quick-card capability-card">
          <span className="quick-number">01 — TRANSCRIÇÃO</span>
          <strong>Transcrição</strong>
          <p>Transcrição de áudio e vídeo com identificação e organização dos falantes.</p>
        </article>

        <article className="quick-card capability-card">
          <span className="quick-number">02 — ANÁLISE VISUAL</span>
          <strong>Análise Visual</strong>
          <p>
            Descrição visual da gravação para registrar compartilhamentos de tela,
            documentos exibidos e mudanças relevantes de cena.
          </p>
        </article>

        <article className="quick-card capability-card">
          <span className="quick-number">03 — RELATÓRIOS</span>
          <strong>Relatórios</strong>
          <p>
            Geração de relatórios estruturados em DOCX e PDF para conferência e uso
            profissional.
          </p>
        </article>
      </div>
    </section>
  )
}
