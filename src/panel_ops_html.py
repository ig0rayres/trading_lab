"""HTML shells for operational panel (login, central, signals, prodigy, performance)."""
from __future__ import annotations

import html
import json
import os
from pathlib import Path
from typing import Any

try:
    from .panel_ops_data import PERFORMANCE_LABEL_GROSS
except ImportError:
    from panel_ops_data import PERFORMANCE_LABEL_GROSS

OPERATOR_PANEL_PATHS = frozenset({
    '/', '/central', '/sinais', '/estrategias', '/analise-google', '/prodigy', '/performance',
    '/ordens', '/historico', '/backtest', '/login',
})

# N73 — navegação tipo RoboQuant (Feed → Strategy → Backtest → Trader → Performance → Journal).
_PANEL_NAV_GROUPS: tuple[tuple[str, tuple[tuple[str, str, str, str | None], ...]], ...] = (
    (
        'Visão',
        (
            ('central', '/', 'Painel', 'Overview'),
        ),
    ),
    (
        'Pipeline',
        (
            ('sinais', '/sinais', 'Feed', 'Pérola · inbox principal'),
            ('estrategias', '/estrategias', 'Estratégias', 'Strategy'),
            ('backtest', '/backtest', 'Backtest', 'Research run'),
        ),
    ),
    (
        'Execução',
        (
            ('ordens', '/ordens', 'Ordens', 'Trader'),
            ('performance', '/performance', 'Performance', 'Equity'),
            ('historico', '/historico', 'Histórico', 'Journal'),
        ),
    ),
    (
        'Pesquisa',
        (
            ('prodigy', '/prodigy', 'Prodígio', None),
            ('analise_google', '/analise-google', 'Análise Google', None),
        ),
    ),
)

# N70 — cap SSR rows in collapsed sections (full data remains on GET /api/signals).
SIGNALS_AUDIT_SSR_MAX_ROWS = 40
SIGNALS_INVENTORY_SSR_MAX_ITEMS = 100
SIGNALS_POOL_SSR_MAX_ITEMS = 100
SIGNALS_C2_CANDIDATES_SSR_MAX = 100
SIGNALS_OPERATING_HISTORY_SSR_MAX = 100

_N70_MORE_DETAILS_SUMMARY = (
    'Mais detalhes (operação, inventário, Collective2, Prodígio, auditoria…)'
)

_TIP_LABEL_PT = {
    'research_tip': 'dica de pesquisa',
    'suggestion': 'sugestão',
}

_N43_UNAVAILABLE_MAIN = 'Análise Google indisponível: modelo ou dependência ausente.'
_N43_SUBTITLE = 'Dica de pesquisa — não autoriza ordem. Live desligado.'
_N43_FOOTER = 'Esta análise é só pesquisa. Não autoriza ordem.'
_N43_EMPTY_TIPS = 'Nenhuma dica de pesquisa neste relatório.'

_N48_COPY_SECTION = 'Cópia de terceiros'
_N48_AUDIT_SECTION = 'Auditoria de ingresso'
_N50_OPERATING_SECTION = 'Em operação / assinados'
_N50_C2_SECTION = 'Collective2'
_N50_C2_EMPTY = 'Collective2: cópia paper fechada — nenhum provedor na lista nomeada.'
_N50_C2_ALLOWLIST = 'Collective2: cópia paper só para os provedores nomeados.'
_N50_C2_SUBTITLE = 'Marketplace Collective2 — lista nomeada; elegível no ranking não é aprovação.'
_N50_C2_SNAPSHOT_LABEL = 'Instantâneo de ordens ativas no disco — não é ticket. execution_authorized: false.'
_N48_COPY_EMPTY = 'Nenhuma cópia de terceiro em operação.'
_N48_COPY_PERF_EMPTY = 'Sem fills confirmados nesta cópia.'
_N48_COLLECTIVE2 = 'Collective2: cópia fechada — nenhum provedor aprovado.'
_N48_AUDIT_EMPTY = 'Nenhum sinal neste destino.'
_N48_AUDIT_SUBTITLE = 'Auditoria de ingresso — origem, destino e motivo. Não é fill.'
_N48_COPY_SUBTITLE = 'Cópia de terceiros (TradingView / provedores). Não é fill.'
_N48_FOOTER = (
    'O painel não envia ordem. Live desligado. Valores brutos se o custo não estiver completo.'
)
_N48_RESEARCH_NOTE = 'Cópias de pesquisa (Prodígio) — não são operação.'
_N49_INVENTORY_SECTION = 'Inventário de sinais'
_N49_ADOPTION_SECTION = 'Critérios de adoção'
_N49_POOL_SECTION = 'Candidatos ao pool (Prodígio)'
_N50_POOL_SECTION = 'Candidatos Prodígio (pesquisa)'
_N49_INVENTORY_EMPTY = 'Nenhum sinal neste inventário.'
_N49_POOL_EMPTY = 'Nenhum candidato de pesquisa no pool.'
_N49_POOL_SUBTITLE = 'Pesquisa — não autoriza ordem / não promove.'
_N51_PREAPPROVAL_SECTION = 'Pérola — centro da plataforma'
_N51_PREAPPROVAL_SUBTITLE = (
    'Inbox principal: candidatos (todas as plataformas) e sinais adotados para demo. '
    'Métricas = pesquisa. Adotar prepara cópia; não é fill. Live desligado.'
)
_INBOX_CANDIDATES_HEADING = '1. Candidatos'
_INBOX_ADOPTED_HEADING = '2. Sinais adotados'
_INBOX_ADOPTED_EMPTY = 'Nenhum sinal adotado. Use «Adotar para execução (demo)» na tabela de candidatos.'
_N67_PRODIGY_YOUNG_HEADING = 'Prodígio — histórico menor que 6 meses'
_N67_PRODIGY_YOUNG_NOTE = (
    'Sub-sessão de pesquisa: bom desempenho na janela 15d com histórico canônico curto. '
    'Não substitui a lista principal nem autoriza ordem sozinha.'
)
_N64_ADOPT_DEMO_BUTTON = 'Adotar para execução (demo)'
_N64_ADOPTED_DEMO_BADGE = 'Adotado · demo'
_N63_PEARL_CRITERIA = (
    'Prodígio 15d: janela 15 dias, mín. 5 ops em 3 dias. Collective2 / TradingView conforme coleta. '
    'Pesquisa — não é fill.'
)
_N51_PREAPPROVAL_EMPTY = (
    'Nenhum candidato elegível no momento. '
    'Use Atualizar candidatos para recalcular no servidor.'
)
_N48_COPY_EMPTY_HINT = 'Aprove um provedor acima para iniciar.'
_PREAPPROVAL_METRIC_LABELS: dict[str, str] = {
    'win_rate_pct': 'Percentual de acertos (pesquisa)',
    'shrunk_win_rate_pct': 'Acertos encolhidos % (pesquisa)',
    'profit_factor_reported': 'Fator de lucro (pesquisa)',
    'reported_pnl_sum': 'Resultado reportado (pesquisa)',
    'net_return_pct': 'Retorno líquido % (pesquisa)',
    'max_drawdown_pct': 'Drawdown máximo % (pesquisa)',
    'prodigy_score': 'Score Prodígio (pesquisa)',
    'score': 'Score (pesquisa)',
    'status': 'Status (pesquisa)',
}
_PREAPPROVAL_DISPLAY_METRIC_KEYS = tuple(_PREAPPROVAL_METRIC_LABELS.keys())

_STRATEGY_PHASE_LABELS = {
    'research': 'pesquisa',
    'shadow': 'sombra',
    'paper_limited': 'paper limitado',
    'paper_validated': 'paper validado',
}

_PANEL_CSS = '''
:root{
--color-canvas:#F1F5F9;--color-surface:#FFFFFF;--color-sidebar:#0F172A;
--color-sidebar-muted:#94A3B8;--color-sidebar-active:#E2E8F0;--color-sidebar-active-bg:#1E293B;
--color-foreground:#0F172A;--color-muted:#64748B;--color-border:#CBD5E1;--color-ring:#0284C7;
--color-primary:#0369A1;--color-primary-fg:#FFFFFF;--color-destructive:#B91C1C;
--color-success-bg:#ECFDF5;--color-success-fg:#065F46;
--color-warning-bg:#FFFBEB;--color-warning-fg:#92400E;
--color-danger-bg:#FEF2F2;--color-danger-fg:#991B1B;
--color-research-bg:#F8FAFC;--color-research-border:#94A3B8;
--radius-sm:4px;--radius-md:8px;--radius-lg:12px;
--text-xs:12px;--text-sm:14px;--text-base:16px;--text-lg:18px;--text-xl:20px;
--space-4:16px;--space-6:24px;
--bg-canvas:var(--color-canvas);--bg-card:var(--color-surface);--text-primary:var(--color-foreground);
--text-muted:var(--color-muted);--border-subtle:var(--color-border);
--action-primary:var(--color-primary);--action-danger:var(--color-destructive);
--status-research-bg:var(--color-research-bg);--status-research-text:var(--color-muted);
--status-active-bg:var(--color-success-bg);--status-active-text:var(--color-success-fg);
--status-warning-bg:var(--color-warning-bg);--status-warning-text:var(--color-warning-fg);
}
body{font:var(--text-base) Inter,system-ui,sans-serif;margin:0;
background:var(--color-canvas);color:var(--color-foreground)}
.panel-shell{min-height:100vh;display:flex;flex-direction:column}
.panel-topbar{height:48px;display:flex;align-items:center;justify-content:space-between;
padding:0 var(--space-4);background:var(--color-surface);border-bottom:1px solid var(--color-border)}
.env-badge{font-size:var(--text-sm);font-weight:600}.env-dot{color:var(--color-success-fg)}
.layout{display:flex;flex:1;min-height:0;align-items:stretch}
.side{width:248px;min-width:248px;background:var(--color-sidebar);color:var(--color-sidebar-active);
padding:var(--space-4) var(--space-4) var(--space-6);display:flex;flex-direction:column;gap:2px;
position:sticky;top:48px;align-self:flex-start;height:calc(100vh - 48px);overflow-y:auto;
box-shadow:2px 0 12px rgba(15,23,42,.12)}
.side-brand{margin-bottom:var(--space-4);font-weight:700;line-height:1.3}
.side-brand__tag{display:block;font-size:var(--text-xs);font-weight:500;color:var(--color-sidebar-muted);
margin-top:4px}
.badge-ops{font-size:var(--text-xs);background:var(--color-sidebar-active-bg);
padding:2px 6px;border-radius:var(--radius-sm);margin-left:6px;font-weight:500}
.nav-group{margin:10px 0 2px}
.nav-group__label{display:block;font-size:11px;font-weight:600;letter-spacing:.08em;text-transform:uppercase;
color:var(--color-sidebar-muted);padding:6px 12px 4px;opacity:.9}
.nav-link{color:var(--color-sidebar-muted);text-decoration:none;display:flex;flex-direction:column;
gap:2px;padding:10px 12px;border-radius:var(--radius-md);border-left:3px solid transparent;
transition:background .15s ease,color .15s ease}
.nav-link__title{font-weight:600;font-size:var(--text-sm)}
.nav-link__hint{font-size:11px;font-weight:400;opacity:.85;line-height:1.25}
.nav-link:hover{background:rgba(30,41,59,.55);color:var(--color-sidebar-active)}
.nav-link:focus-visible{outline:3px solid var(--color-ring);outline-offset:2px}
.nav-link--active{color:var(--color-sidebar-active);background:var(--color-sidebar-active-bg);
border-left-color:var(--color-primary)}
.side-version{margin-top:auto;padding-top:var(--space-4);font-size:var(--text-xs);
color:var(--color-sidebar-muted);border-top:1px solid rgba(148,163,184,.2)}
.main{flex:1;padding:var(--space-6);background:var(--color-canvas);max-width:1200px;width:100%}
.workflow-steps{display:flex;flex-wrap:wrap;gap:8px;margin:0 0 var(--space-4);padding:0;list-style:none}
.workflow-steps li{font-size:var(--text-xs);padding:6px 10px;border-radius:var(--radius-sm);
background:var(--color-surface);border:1px solid var(--color-border);color:var(--color-muted)}
.workflow-steps li.workflow-steps__active{border-color:var(--color-primary);color:var(--color-primary);
font-weight:600;background:var(--color-research-bg)}
.form-grid{display:grid;gap:12px;max-width:520px}
.form-grid label{font-size:var(--text-sm);display:flex;flex-direction:column;gap:4px}
.form-grid input,.form-grid select{padding:10px;border:1px solid var(--color-border);
border-radius:var(--radius-md);font:inherit}
.perf-kpi-grid{display:grid;grid-template-columns:repeat(auto-fit,minmax(160px,1fr));gap:12px;margin:12px 0}
.perf-kpi{padding:14px 16px;border-radius:var(--radius-md);border:1px solid var(--border-subtle);
background:var(--color-surface)}
.perf-kpi__label{font-size:var(--text-xs);color:var(--text-muted);text-transform:uppercase;letter-spacing:.06em}
.perf-kpi__value{font-size:var(--text-xl);font-weight:700;margin-top:4px;font-variant-numeric:tabular-nums}
.perf-bars{margin:16px 0}
.perf-bar{display:flex;align-items:center;gap:10px;margin:8px 0;font-size:var(--text-sm)}
.perf-bar__name{flex:0 0 140px;font-weight:500}
.perf-bar__track{flex:1;height:10px;border-radius:4px;background:var(--color-research-bg);overflow:hidden}
.perf-bar__fill{height:100%;background:var(--color-primary);border-radius:4px;min-width:2px}
.perf-bar__val{flex:0 0 88px;text-align:right;font-variant-numeric:tabular-nums}
.page-header{margin-bottom:var(--space-6)}
.page-header__row{display:flex;flex-wrap:wrap;align-items:flex-start;justify-content:space-between;gap:12px}
.page-header h1{margin:0 0 4px;font-size:var(--text-xl);font-weight:600}
.research-banner{padding:12px var(--space-4);margin-bottom:var(--space-4);
background:var(--color-research-bg);border:1px dashed var(--color-research-border);
border-radius:var(--radius-md);font-size:var(--text-sm)}
.section-header{display:flex;flex-wrap:wrap;align-items:center;justify-content:space-between;gap:8px;margin:8px 0}
.login-wrap{min-height:100vh;display:flex;align-items:center;justify-content:center;padding:var(--space-4)}
.login-card{max-width:420px;width:100%;padding:var(--space-6);background:var(--color-surface);
border:1px solid var(--color-border);border-radius:var(--radius-lg)}
.login-badge{display:inline-block;padding:4px 10px;border-radius:var(--radius-sm);
background:var(--color-success-bg);color:var(--color-success-fg);font-size:var(--text-xs);font-weight:600;margin:8px 0}
.login-card label{display:block;margin:12px 0;font-size:var(--text-sm)}
.login-card input{width:100%;padding:10px;margin-top:4px;border:1px solid var(--color-border);
border-radius:var(--radius-md);font:inherit}
.login-footer{margin-top:var(--space-4);font-size:var(--text-sm);color:var(--color-muted)}
.card{background:var(--bg-card);border:1px solid var(--border-subtle);border-radius:var(--radius-md);
padding:var(--space-4);margin:8px 0}
.muted{color:var(--text-muted)}
.btn{display:inline-block;padding:10px 16px;border-radius:var(--radius-md);border:none;cursor:pointer;
font-weight:600;font-size:var(--text-sm);min-height:44px;text-decoration:none;text-align:center}
.btn-primary{background:var(--action-primary);color:var(--color-primary-fg)}
.btn-danger-outline{background:transparent;color:var(--action-danger);
border:1px solid var(--action-danger)}
.btn-outline{background:transparent;color:var(--color-primary);border:1px solid var(--color-primary)}
.btn-ghost{background:transparent;color:var(--color-muted);border:1px solid var(--color-border)}
.btn-ghost:hover{color:var(--color-foreground)}
.inline-alert{padding:10px 12px;border-radius:var(--radius-md);margin:8px 0;font-size:var(--text-sm)}
.inline-alert--loading{background:var(--color-research-bg);color:var(--color-muted)}
.inline-alert--ok{background:var(--color-success-bg);color:var(--color-success-fg)}
.inline-alert--err{background:var(--color-danger-bg);color:var(--color-danger-fg)}
.inline-alert--warn{background:var(--color-warning-bg);color:var(--color-warning-fg)}
.metrics-block{display:flex;flex-direction:column;gap:4px;font-size:var(--text-sm)}
.metrics-block .metric{display:block;color:var(--text-primary)}
.empty-state{padding:16px;border-radius:var(--radius-md);background:var(--status-research-bg);
color:var(--status-research-text);border:1px solid var(--border-subtle)}
.badge-status{display:inline-block;padding:4px 8px;border-radius:var(--radius-sm);
font-size:var(--text-xs);font-weight:500}
.badge-status--pending{background:var(--status-research-bg);color:var(--status-research-text)}
.badge-status--approved{background:var(--status-active-bg);color:var(--status-active-text)}
.badge-status--rejected{background:var(--status-warning-bg);color:var(--status-warning-text)}
.inbox-section-title{margin:20px 0 8px;font-size:var(--text-lg);font-weight:600}
.inbox-table{width:100%;margin-bottom:8px}
.pearl-hero{background:var(--bg-card);border:2px solid var(--color-primary);border-radius:var(--radius-lg);
padding:var(--space-4) var(--space-5);margin:0 0 var(--space-4)}
.pearl-hero h2{margin-top:0;font-size:var(--text-xl)}
.pearl-criteria{margin:8px 0 12px;padding:10px 12px;border-radius:var(--radius-md);
background:var(--status-research-bg);color:var(--status-research-text);font-size:var(--text-sm);line-height:1.45}
details.signals-secondary{margin:10px 0;border:1px solid var(--border-subtle);border-radius:var(--radius-md);
padding:0;background:var(--bg-card)}
details.signals-secondary>summary{cursor:pointer;font-weight:600;padding:12px 16px;list-style:none}
details.signals-secondary>summary::-webkit-details-marker{display:none}
details.signals-secondary[open]>summary{border-bottom:1px solid var(--border-subtle)}
.signals-secondary__body{padding:12px 16px 16px}
details.signals-more{border-width:2px}
.signals-more__body{padding:8px 12px 12px}
.signals-more__body details.signals-secondary{margin:8px 0}
.ssr-truncate-note{margin:8px 0;font-size:var(--text-sm)}
table{width:100%;border-collapse:collapse}td,th{border:1px solid var(--border-subtle);padding:12px 16px;
text-align:left;font-size:var(--text-sm);font-variant-numeric:tabular-nums}
.warn{background:var(--status-warning-bg);border:1px solid #e6c48a;padding:12px;border-radius:var(--radius-md);
color:var(--status-warning-text)}
.brake-strip{padding:12px 16px;border-radius:8px;margin:8px 0;display:flex;flex-wrap:wrap;
align-items:center;gap:12px;justify-content:space-between;transition:background .2s,color .2s}
.brake-strip--active{background:#7A1218;color:#FFF7F5}
.brake-strip--released{background:#1C4A52;color:#E6F4F4}
.brake-strip__body{flex:1;min-width:200px}
.brake-strip__title{font-size:22px;font-weight:700;margin:0}
.brake-strip__help{font-size:14px;margin:4px 0 0}
.brake-strip__cta{padding:10px 16px;border-radius:8px;cursor:pointer;font:inherit;font-weight:600;min-height:44px}
.brake-strip--active .brake-strip__cta{background:#FFF7F5;color:#7A1218;border:none}
.brake-strip--released .brake-strip__cta{background:transparent;color:#FFF7F5;border:2px solid #E6B6B6}
.brake-strip__cta:focus-visible{outline:3px solid #F0C14B;outline-offset:3px}
@media (prefers-reduced-motion:reduce){.brake-strip{transition:none}}
.demo-strip--off{background:#5C3D0A;color:#FFF8EB}
.demo-strip--on{background:#1B4D3A;color:#E8F8F0}
.demo-strip--off .demo-strip__cta{background:#FFF8EB;color:#5C3D0A;border:none}
.demo-strip--on .demo-strip__cta{background:transparent;color:#E8F8F0;border:2px solid #A8D5C2}
.mono{font-family:ui-monospace,SFMono-Regular,Menlo,monospace}
'''


def esc(value: Any) -> str:
    return html.escape(str(value), quote=True)


def _trade_side_label(side: Any) -> str:
    raw = str(side or '').lower()
    if raw in ('sell', 'short'):
        return 'SHORT'
    if raw in ('buy', 'long'):
        return 'LONG'
    return str(side or '—')


def _deferred_signals_section_html(block: dict[str, Any] | None) -> str:
    data = block if isinstance(block, dict) else {}
    pending = data.get('pending') or []
    rows = ''.join(
        f'<tr><td class="mono">{esc(r.get("symbol"))}</td>'
        f'<td>{esc(_trade_side_label(r.get("side")))}</td>'
        f'<td class="mono">{esc(r.get("deferred_at") or "—")}</td>'
        f'<td>{esc(r.get("provider") or "—")}</td>'
        f'<td>{esc(r.get("defer_reason") or "MARKET_CLOSED")}</td>'
        f'<td>{esc(r.get("outcome") or "pending")}</td></tr>'
        for r in pending
        if isinstance(r, dict)
    ) or '<tr><td colspan="6">Nenhum sinal aguardando abertura.</td></tr>'
    last = data.get('last_discarded') if isinstance(data.get('last_discarded'), dict) else None
    disc_line = '<p class="muted">Último descarte na abertura: nenhum.</p>'
    if last:
        disc_line = (
            '<p class="muted">Último descarte na abertura: '
            f'{esc(last.get("symbol"))} · {esc(_trade_side_label(last.get("side")))} · '
            f'{esc(last.get("reason") or "—")} · {esc(last.get("discarded_at") or "—")}</p>'
        )
    return (
        '<h2>Aguardando abertura</h2>'
        '<p class="muted">Sinais US enfileirados com bolsa fechada — sem ordem na corretora até reavaliação.</p>'
        f'{disc_line}'
        '<table><thead><tr><th>Ativo</th><th>Lado</th><th>Adiado em</th><th>Provedor</th>'
        '<th>Motivo</th><th>Status</th></tr></thead>'
        f'<tbody>{rows}</tbody></table>'
    )


def render_login_page(*, error: str | None = None) -> str:
    err = (
        '<p role="alert" class="warn">Não foi possível entrar. Verifique a senha.</p>'
        if error
        else ''
    )
    return f'''<!doctype html><html lang="pt-BR"><head><meta charset="utf-8"><title>Entrar — Trading Lab</title>
<style>{_PANEL_CSS}</style></head><body><div class="login-wrap">
<main class="login-card"><h1>Trading Lab — Painel operador</h1>
<span class="login-badge">Paper · Live desligado</span>{err}
<form method="post" action="/api/login"><label>E-mail<input name="email" type="email"
placeholder="operador@demo" autocomplete="username"></label>
<label>Senha<input name="password" type="password" required autocomplete="current-password"></label>
<button class="btn btn-primary" type="submit" style="width:100%">Entrar</button></form>
<p class="login-footer">Pesquisa não autoriza ordem no painel.</p></main></div></body></html>'''


def _topbar_html() -> str:
    return (
        '<header class="panel-topbar" role="banner">'
        '<span class="env-badge"><span class="env-dot" aria-hidden="true">●</span> '
        'Paper · Live desligado</span>'
        '<a class="btn btn-ghost" href="/login">Sair</a>'
        '</header>'
    )


def _page_header(title: str, subtitle: str, actions: str = '') -> str:
    actions_html = f'<div class="page-header__actions">{actions}</div>' if actions else ''
    return (
        f'<header class="page-header"><div class="page-header__row">'
        f'<div><h1>{esc(title)}</h1><p class="muted">{esc(subtitle)}</p></div>'
        f'{actions_html}</div></header>'
    )


def _wrap_panel_page(
    *,
    title: str,
    active: str,
    page_title: str,
    subtitle: str,
    body: str,
    research_banner: str = '',
    scripts: str = '',
) -> str:
    header = _page_header(page_title, subtitle)
    banner = research_banner
    script_tag = f'<script>{scripts}</script>' if scripts else ''
    return (
        f'<!doctype html><html lang="pt-BR"><head><meta charset="utf-8">'
        f'<title>{esc(title)}</title><style>{_PANEL_CSS}</style></head><body>'
        f'<div class="panel-shell">{_topbar_html()}'
        f'<div class="layout">{_nav(active)}<main class="main">{header}{banner}{body}</main></div>'
        f'</div><!-- PanelShell v3 N73-RoboQuant parity -->{script_tag}</body></html>'
    )


def _workflow_steps_html(active: str) -> str:
    steps = (
        ('central', '1 · Overview'),
        ('sinais', '2 · Feed'),
        ('estrategias', '3 · Strategy'),
        ('backtest', '4 · Backtest'),
        ('ordens', '5 · Trader'),
        ('performance', '6 · Performance'),
    )
    items = []
    for key, label in steps:
        cls = 'workflow-steps__active' if key == active else ''
        items.append(f'<li class="{cls}">{esc(label)}</li>')
    return (
        '<nav aria-label="Fluxo RoboQuant adaptado">'
        f'<ol class="workflow-steps">{"".join(items)}</ol></nav>'
    )


def _nav(active: str) -> str:
    parts = [
        '<nav class="side panel-sidebar" aria-label="Menu principal">',
        '<div class="side-brand">Trading Lab<span class="badge-ops">Paper</span>'
        '<span class="side-brand__tag">Pipeline Feed → Performance</span></div>',
    ]
    for group_label, links in _PANEL_NAV_GROUPS:
        parts.append(f'<div class="nav-group"><span class="nav-group__label">{esc(group_label)}</span>')
        for key, href, title, hint in links:
            cls = 'nav-link nav-link--active' if key == active else 'nav-link'
            aria = ' aria-current="page"' if key == active else ''
            hint_html = (
                f'<span class="nav-link__hint">{esc(hint)}</span>' if hint else ''
            )
            parts.append(
                f'<a class="{cls}" href="{href}"{aria}>'
                f'<span class="nav-link__title">{esc(title)}</span>{hint_html}</a>'
            )
        parts.append('</div>')
    parts.append('<span class="side-version">Shell v3 · ISS-022 / N73</span></nav>')
    return ''.join(parts)


def _demo_strip_html(*, demo_on: bool, kill_active: bool) -> str:
    if demo_on:
        mod = 'brake-strip demo-strip--on'
        title = 'Operação demo ligada'
        help_txt = (
            'Laço Collective2 adotado → fila → paper ativo (Gates A/B). Live desligado.'
        )
        if kill_active:
            help_txt += ' Freio de emergência ainda bloqueia ordens novas.'
        cta = (
            '<button type="button" class="brake-strip__cta demo-strip__cta" '
            'id="demo-off">Desligar operação demo</button>'
        )
    else:
        mod = 'brake-strip demo-strip--off'
        title = 'Operação demo desligada'
        help_txt = (
            'Adotar prepara cópia C2; ligue aqui para enfileirar mudanças C2 dos ids adotados.'
        )
        cta = (
            '<button type="button" class="brake-strip__cta demo-strip__cta" '
            'id="demo-on">Ligar operação demo</button>'
        )
    return (
        f'<div class="{mod}" role="status">'
        f'<div class="brake-strip__body"><p class="brake-strip__title">{esc(title)}</p>'
        f'<p class="brake-strip__help">{esc(help_txt)}</p></div>{cta}</div>'
    )


def _brake_strip_html(kill_active: bool) -> str:
    if kill_active:
        mod = 'brake-strip--active'
        title = 'Freio de emergência ativo'
        help_txt = 'Ordens demo novas bloqueadas.'
        cta = '<button type="button" class="brake-strip__cta" id="kill-off">Liberar freio</button>'
    else:
        mod = 'brake-strip--released'
        title = 'Freio liberado'
        help_txt = 'Outros limites ainda valem.'
        cta = '<button type="button" class="brake-strip__cta" id="kill-on">Ativar freio</button>'
    return (
        f'<div class="brake-strip {mod}" role="status">'
        f'<div class="brake-strip__body"><p class="brake-strip__title">{esc(title)}</p>'
        f'<p class="brake-strip__help">{esc(help_txt)}</p></div>{cta}</div>'
    )


_TRIGGER_PATCH_SCRIPT = '''
async function patchTriggers(body){const res=await fetch('/api/triggers',{method:'PATCH',
headers:{'Content-Type':'application/json'},credentials:'same-origin',body:JSON.stringify(body)});
if(res.status===401){location.href='/login';return;}
if(!res.ok){alert('Não foi possível atualizar os interruptores.');return;}
location.reload();}
async function patchKill(on){await patchTriggers({kill_switch_on:on});}
const killOn=document.getElementById('kill-on');
if(killOn)killOn.onclick=()=>patchKill(true);
const killOff=document.getElementById('kill-off');
if(killOff)killOff.onclick=()=>patchKill(false);
const demoOn=document.getElementById('demo-on');
if(demoOn)demoOn.onclick=()=>patchTriggers({demo_operation_on:true});
const demoOff=document.getElementById('demo-off');
if(demoOff)demoOff.onclick=()=>patchTriggers({demo_operation_on:false});
function collectRiskLimitsForm(form){
const body={};
form.querySelectorAll('input[name]').forEach((el)=>{
if(el.disabled||!el.name){return;}
const raw=String(el.value||'').trim();
if(raw===''){return;}
body[el.name]=el.type==='number'?Number(raw):raw;});
return body;}
const riskForm=document.getElementById('risk-limits-form');
if(riskForm){riskForm.addEventListener('submit',async(e)=>{
e.preventDefault();await patchTriggers(collectRiskLimitsForm(riskForm));});}
'''

_STRATEGY_PHASE_ALL = ('research', 'shadow', 'paper_limited', 'paper_validated')
_STRATEGY_PHASE_PAPER = frozenset({'paper_limited', 'paper_validated'})

_STRATEGY_PHASE_CONTROL_SCRIPT = '''
async function patchStrategyPhase(strategyKey,phase){const res=await fetch(
'/api/strategies/'+encodeURIComponent(strategyKey),{method:'PATCH',
headers:{'Content-Type':'application/json'},credentials:'same-origin',
body:JSON.stringify({phase})});
if(res.status===401){location.href='/login';return;}
if(!res.ok){alert('Não foi possível atualizar a fase.');return;}
location.reload();}
document.querySelectorAll('select.strategy-phase-select').forEach((el)=>{
const initial=el.dataset.initialPhase||'';
el.addEventListener('change',()=>{const next=el.value;if(next===initial){return;}
patchStrategyPhase(el.dataset.strategyKey,next);});});
'''


def _operator_strips_html(triggers: dict[str, Any] | None) -> tuple[str, str]:
    flags = (triggers or {}).get('control_flags') or {}
    kill_active = flags.get('kill_switch_on') is True
    demo_on = flags.get('demo_operation_on') is True
    brake = _brake_strip_html(kill_active)
    demo = _demo_strip_html(demo_on=demo_on, kill_active=kill_active)
    return f'{brake}{demo}', _TRIGGER_PATCH_SCRIPT

_PROVIDER_APPROVAL_SCRIPT = '''
async function setProviderApproval(platform,providerId,action){
  const res=await fetch('/api/signals/providers',{
    method:'POST',headers:{'Content-Type':'application/json'},credentials:'same-origin',
    body:JSON.stringify({platform,provider_id:providerId,action})});
  if(res.status===401){location.href='/login';return;}
  if(!res.ok){alert('Não foi possível registrar a decisão.');return;}
  location.reload();
}
document.querySelectorAll('[data-provider-action]').forEach(btn=>{
  btn.onclick=()=>setProviderApproval(
    btn.dataset.platform,btn.dataset.providerId,btn.dataset.providerAction);
});
'''

_CANDIDATES_RELOAD_HINT = (
    'Recalcula o ranking Feature 4 / Prodígio 15d no servidor e atualiza o Inbox pérola. '
    'Não aprova nem envia ordem.'
)

_BACKTEST_RUN_SCRIPT = '''
(async function(){
  const form=document.getElementById('backtest-form');
  const box=document.getElementById('backtest-feedback');
  if(!form||!box)return;
  form.addEventListener('submit',async(e)=>{
    e.preventDefault();
    const btn=form.querySelector('button[type="submit"]');
    btn.disabled=true;
    box.hidden=false;
    box.className='inline-alert inline-alert--loading';
    box.textContent='Executando ciclo research-only…';
    const period=form.period_days.value||30;
    const mode=form.mode.value||'feed_strategy';
    try{
      const res=await fetch('/api/backtest/run',{
        method:'POST',
        headers:{'Content-Type':'application/json'},
        credentials:'same-origin',
        body:JSON.stringify({period_days:Number(period),mode})
      });
      const data=await res.json().catch(()=>({}));
      if(!res.ok){
        box.className='inline-alert inline-alert--err';
        box.textContent=data.detail||data.reject_code||'Falha no backtest.';
        return;
      }
      box.className='inline-alert inline-alert--ok';
      box.textContent=(
        'Status: '+data.status+
        ' · decisões: '+(data.decision_count??'—')+
        ' · orders_sent: '+(data.orders_sent??0)
      );
      const out=document.getElementById('backtest-last-json');
      if(out) out.textContent=JSON.stringify(data,null,2);
    }catch(_err){
      box.className='inline-alert inline-alert--err';
      box.textContent='Falha de rede.';
    }finally{
      btn.disabled=false;
    }
  });
})();
'''

_CANDIDATES_RELOAD_SCRIPT = '''
(async function(){
  const btn=document.getElementById('reload-candidates');
  const box=document.getElementById('reload-feedback');
  if(!btn||!box)return;
  const failClosed='Não foi possível atualizar. A fila anterior foi mantida.';
  const waitEnded='A espera terminou antes da resposta do servidor. A fila anterior foi mantida.';
  const clientWaitMs=45000;
  const fmtClock=(iso)=>{
    if(!iso)return'';
    try{
      const d=new Date(iso);
      if(Number.isNaN(d.getTime()))return'';
      return d.toLocaleTimeString('pt-BR',{hour:'2-digit',minute:'2-digit'});
    }catch(_e){return'';}
  };
  btn.onclick=async()=>{
    let timer=null;
    let settled=false;
    const release=()=>{
      if(settled)return;
      settled=true;
      if(timer!==null){clearTimeout(timer);timer=null;}
      btn.disabled=false;
      btn.removeAttribute('aria-busy');
    };
    btn.disabled=true;
    btn.setAttribute('aria-busy','true');
    box.hidden=false;
    box.className='inline-alert inline-alert--loading';
    box.textContent='Atualizando candidatos…';
    try{
      const controller=new AbortController();
      timer=setTimeout(()=>controller.abort(),clientWaitMs);
      const res=await fetch('/api/signals/candidates/refresh',{
        method:'POST',headers:{'Content-Type':'application/json'},
        credentials:'same-origin',body:JSON.stringify({}),
        signal:controller.signal});
      if(res.status===401){release();location.href='/login';return;}
      const data=await res.json().catch(()=>({}));
      if(res.status===429){
        box.className='inline-alert inline-alert--err';
        box.textContent='Aguarde antes de atualizar de novo.';
        return;
      }
      if(!res.ok){
        box.className='inline-alert inline-alert--err';
        box.textContent=data.message||failClosed;
        return;
      }
      const clock=fmtClock(data.refreshed_at);
      box.className='inline-alert inline-alert--ok';
      box.textContent=clock
        ?'Candidatos atualizados às '+clock+'.'
        :(data.message||'Critérios ao vivo aplicados no servidor.');
      setTimeout(()=>location.reload(),500);
    }catch(err){
      box.className='inline-alert inline-alert--err';
      const aborted=err&&(err.name==='AbortError'||err.name==='TimeoutError');
      box.textContent=aborted?waitEnded:failClosed;
    }finally{
      release();
    }
  };
})();
'''


def _webhook_health_line(ph: dict[str, Any] | None) -> str:
    ph = ph or {}
    for comp in ph.get('components') or []:
        if not isinstance(comp, dict):
            continue
        if str(comp.get('id') or '') == 'webhook':
            return (
                f'Webhook: <strong>{esc(comp.get("status") or "—")}</strong> · '
                f'{esc(comp.get("detail") or "—")}'
            )
    return 'Webhook: <strong>—</strong> · sem leitura no semáforo'


def _platform_health_block(
    ph: dict[str, Any] | None,
    *,
    last_tradingview_received_at: str | None = None,
) -> str:
    ph = ph or {}
    overall = ph.get('overall') or 'unknown'
    comp_rows = ''.join(
        f'<tr><td>{esc(c.get("id", ""))}</td>'
        f'<td>{esc(c.get("status", ""))}</td>'
        f'<td>{esc(c.get("detail", ""))}</td></tr>'
        for c in (ph.get('components') or [])
    ) or '<tr><td colspan="3">Aguardando primeira checagem automática (v4-ops)</td></tr>'
    tv_at = last_tradingview_received_at or 'nenhum registrado'
    return (
        f'<h2>Plataforma — semáforo</h2>'
        f'<p class="muted">Agregado: <strong>{esc(overall)}</strong> · '
        f'atualizado em {esc(ph.get("generated_at", "—"))}</p>'
        f'<p class="muted">{_webhook_health_line(ph)} · '
        f'Último TradingView: <strong>{esc(tv_at)}</strong></p>'
        f'<table><thead><tr><th>Componente</th><th>Status</th><th>Detalhe</th></tr></thead>'
        f'<tbody>{comp_rows}</tbody></table>'
    )


def _n101_shorting_label(readiness: dict[str, Any] | None) -> str:
    data = readiness if isinstance(readiness, dict) else {}
    if data.get('account_shorting_enabled') is True:
        return 'sim (auditoria gravada)'
    if data.get('account_shorting_enabled') is False:
        return 'não (auditoria gravada)'
    return 'desconhecido'


def _n101_us_sale_audit_html(
    readiness: dict[str, Any] | None,
    audit_ts: str | None,
) -> str:
    shorting = _n101_shorting_label(readiness)
    audit_bit = esc(audit_ts) if audit_ts else '—'
    return (
        '<p class="muted">'
        f'Venda US: <strong>{esc(shorting)}</strong> · '
        f'Auditoria paper: <strong>{audit_bit}</strong></p>'
    )


def _n101_timesfm_queue_notice(state: str | None) -> str:
    if state != 'off_minimum_empty':
        return ''
    return (
        '<p class="warn" role="status">'
        'A fila automática do TimesFM está desligada porque o mínimo está vazio.'
        '</p>'
    )


def _n102_structure_params_notice_html(
    unset: bool,
    missing: list[Any] | None,
) -> str:
    if not unset:
        return ''
    keys = missing if isinstance(missing, list) else []
    detail = ''
    if keys:
        listed = ', '.join(esc(k) for k in keys if k)
        detail = f' Campos em falta: <span class="mono">{listed}</span>.'
    return (
        '<p class="warn" role="status">'
        'A reversão média e os tickets com stop e alvo estruturais esperam o detector de '
        'estrutura, as barras do pivô, o M do zigzag e o K do ATR gravados no painel.'
        f'{detail}</p>'
    )


def _n102_fx_source_label(source: str) -> str:
    if source == 'explicit':
        return 'taxa fixa de reserva (USD_BRL_REFERENCE)'
    if source == 'yahoo':
        return 'cotação ao vivo'
    return source


def _n102_fx_quote_block_html(quote: dict[str, Any] | None) -> str:
    data = quote if isinstance(quote, dict) else {}
    status = str(data.get('status') or 'missing')
    source_lbl = esc(_n102_fx_source_label(str(data.get('source') or '')))
    if status == 'ok':
        rate = esc(data.get('rate') or '—')
        as_of = esc(data.get('as_of_utc') or '—')
        body = (
            f'<p><strong>{rate}</strong> BRL por USD · atualizado em <strong>{as_of}</strong> · '
            f'fonte: {source_lbl}</p>'
        )
        return f'<section class="panel-section"><h2>Câmbio USD/BRL</h2>{body}</section>'
    warnings = {
        'stale': 'A cotação está velha (mais de uma hora). Este número não entra na conta.',
        'missing': 'Sem cotação válida no momento. Nenhuma taxa inventada será usada.',
        'out_of_range': 'A cotação está fora da faixa permitida (2 a 12). Não será usada.',
    }
    msg = warnings.get(status, warnings['missing'])
    as_of = data.get('as_of_utc')
    as_of_bit = (
        f' Última tentativa: <strong>{esc(as_of)}</strong>.'
        if as_of
        else ''
    )
    body = (
        f'<p class="warn" role="status">{esc(msg)}{as_of_bit} Fonte: {source_lbl}.</p>'
    )
    return f'<section class="panel-section"><h2>Câmbio USD/BRL</h2>{body}</section>'


def _n102_us_limits_status_html(status: str | None) -> str:
    code = str(status or '').strip()
    if code == 'us_migration_missing':
        return (
            '<p class="warn" role="status">'
            'O banco ainda não tem as colunas de limite em dólar (migration 004). '
            'O envio na conta americana permanece bloqueado até aplicar a migration.</p>'
        )
    if code == 'us_limits_unconfirmed':
        return (
            '<p class="warn" role="status">'
            'O envio na conta americana permanece bloqueado até você salvar os cinco '
            'limites de perda em dólar (por operação, diário, semanal, agregado e Prodígio).</p>'
        )
    return ''


def _n102_brl_legacy_limits_html(brl_cents: dict[str, Any] | None) -> str:
    data = brl_cents if isinstance(brl_cents, dict) else {}
    if not data:
        return ''
    parts = [
        f'{esc(key)}={esc(val)}'
        for key, val in sorted(data.items())
        if val is not None
    ]
    if not parts:
        return ''
    joined = '; '.join(parts)
    return (
        '<p class="muted">'
        f'Valores antigos em centavos de real no ledger ({joined}): referem-se à B3 '
        'e não são usados na conta americana.</p>'
    )


def _n101_usd_input_attrs(_fx_on: bool) -> str:
    return ''


def _n101_usd_field_value(view: dict[str, Any], key: str) -> str:
    val = view.get(key)
    if val is None:
        return ''
    return esc(val)


def _n101_risk_pct_readout(bundle: dict[str, Any]) -> str:
    timesfm = bundle.get('timesfm') if isinstance(bundle.get('timesfm'), dict) else {}
    op = timesfm.get('operation') if isinstance(timesfm.get('operation'), dict) else {}
    raw = op.get('risk_pct')
    shown = '—' if raw is None else esc(raw)
    return (
        f'<p class="muted">Risco % gravado na operação: <strong>{shown}</strong> '
        '(não define o teto da Central em dólar).</p>'
    )


def _n101_capital_fields_html(view: dict[str, Any], fx_on: bool) -> str:
    dis = _n101_usd_input_attrs(fx_on)
    source = str(view.get('capital_source') or '')
    capital = _n101_usd_field_value(view, 'capital_usd')
    equity_row = ''
    if source == 'broker_equity' and capital:
        equity_row = (
            '<label>Patrimônio em uso (corretora, somente leitura) '
            f'<input type="text" readonly value="{capital}"></label>'
        )
    fallback_val = capital if source == 'explicit_usd' else ''
    return (
        f'{equity_row}'
        '<label>Patrimônio fallback (USD) '
        f'<input name="capital_usd_fallback" type="number" step="any" value="{fallback_val}"{dis}>'
        '</label>'
    )


def _n101_risk_limits_form_html(
    view: dict[str, Any] | None,
    triggers: dict[str, Any] | None,
    bundle: dict[str, Any],
) -> str:
    data = view if isinstance(view, dict) else {}
    flags = (triggers or {}).get('control_flags') or {}
    max_pos = flags.get('max_open_positions')
    if max_pos is None:
        max_pos = data.get('max_open_positions')
    max_pos_val = '' if max_pos is None else esc(max_pos)
    dis = _n101_usd_input_attrs(False)
    status_note = _n102_us_limits_status_html(data.get('us_limits_status'))
    brl_line = _n102_brl_legacy_limits_html(data.get('brl_cents'))
    currency = str(data.get('limits_currency') or '')
    currency_bit = ''
    if currency == 'unconfirmed':
        currency_bit = (
            '<p class="muted">Limites americanos ainda não confirmados em dólar no ledger.</p>'
        )
    return (
        '<section class="panel-section"><h2>Limites em dólar (Central)</h2>'
        f'{status_note}'
        f'{currency_bit}'
        f'{_n101_risk_pct_readout(bundle)}'
        f'{brl_line}'
        '<form id="risk-limits-form" class="form-grid">'
        f'{_n101_capital_fields_html(data, True)}'
        f'{_n101_risk_limits_usd_inputs_html(data, dis)}'
        '<label>Posições abertas máximas '
        f'<input name="max_open_positions" type="number" step="1" min="1" value="{max_pos_val}"></label>'
        '<button type="submit" class="btn btn-primary">Salvar limites</button>'
        '</form></section>'
    )


_N103_FACTOR_LABEL_PT: dict[str, str] = {
    'pe': 'P/L',
    'pb': 'P/VP',
    'dy': 'Dividendo',
    'roe': 'ROE',
    'net_debt_ebitda': 'Dívida líquida/EBITDA',
    'net_debt_equity': 'Dívida líquida/patrimônio',
    'dcf': 'DCF',
    'history_pe': 'P/L histórico',
    'history_pb': 'P/VP histórico',
}


def _n103_factor_line(key: str, factor: Any) -> str:
    if not isinstance(factor, dict):
        return ''
    label = _N103_FACTOR_LABEL_PT.get(key, key)
    val = factor.get('value')
    reason = factor.get('reason')
    if val is not None:
        text = f'{label}: {esc(val)}'
    elif reason:
        text = f'{label}: {esc(_criteria_reason_pt(reason))}'
    else:
        return ''
    return f'<li>{text}</li>'


def _n103_sample_block(entry: Any) -> str:
    if isinstance(entry, str):
        sym = entry.strip()
        return esc(sym) if sym else ''
    if not isinstance(entry, dict):
        return ''
    sym = str(entry.get('symbol') or '').strip()
    sym_html = esc(sym) if sym else '—'
    factors = entry.get('factors')
    if not isinstance(factors, dict) or not factors:
        return sym_html
    lines = ''.join(
        line
        for k in sorted(factors.keys())
        if (line := _n103_factor_line(k, factors[k]))
    )
    if not lines:
        return sym_html
    return f'<div class="n103-sample"><strong>{sym_html}</strong><ul class="n103-factors">{lines}</ul></div>'


def _n103_samples_cell(sample: Any) -> str:
    if not isinstance(sample, list) or not sample:
        return '—'
    parts = [block for entry in sample if (block := _n103_sample_block(entry))]
    return '<br>'.join(parts) if parts else '—'


def _n102_rejection_rows_html(rejections: dict[str, Any]) -> str:
    rows: list[str] = []
    for strategy_key, reasons in sorted(rejections.items()):
        if not isinstance(reasons, dict):
            continue
        for reason, payload in sorted(reasons.items()):
            if not isinstance(payload, dict):
                continue
            count = esc(payload.get('count'))
            sample_html = _n103_samples_cell(payload.get('sample'))
            reason_pt = esc(_criteria_reason_pt(reason))
            rows.append(
                f'<tr><td class="mono">{esc(strategy_key)}</td>'
                f'<td>{reason_pt}</td>'
                f'<td>{count}</td>'
                f'<td>{sample_html}</td></tr>'
            )
    return ''.join(rows)


def _n102_native_rejections_section_html(rejections: dict[str, Any] | None) -> str:
    data = rejections if isinstance(rejections, dict) else {}
    body = _n102_rejection_rows_html(data)
    if not body:
        return (
            '<h3>Motivos da leitura (sem oportunidades)</h3>'
            '<p class="muted">Nenhum motivo registrado nesta leitura.</p>'
        )
    table = (
        '<table><thead><tr><th>Estratégia</th><th>Motivo</th><th>Quantidade</th>'
        '<th>Amostra</th></tr></thead>'
        f'<tbody>{body}</tbody></table>'
    )
    return f'<h3>Motivos da leitura (sem oportunidades)</h3>{table}'


def _n101_native_board_html(board: dict[str, Any] | None) -> str:
    data = board if isinstance(board, dict) else {}
    if data.get('missing'):
        empty = '<p class="muted">arquivo não encontrado</p>'
        return f'<section class="panel-section"><h2>Oportunidades nativas</h2>{empty}</section>'
    opps = data.get('opportunities') or []
    rows = ''.join(
        f'<tr><td class="mono">{esc(o.get("strategy_key"))}</td>'
        f'<td>{esc(o.get("symbol"))}</td>'
        f'<td>{esc(_trade_side_label(o.get("side")))}</td>'
        f'<td>{esc(o.get("entry"))}</td>'
        f'<td>{esc(o.get("stop"))}</td>'
        f'<td>{esc(o.get("target"))}</td></tr>'
        for o in opps
        if isinstance(o, dict)
    )
    if not rows:
        rows = '<tr><td colspan="6">nenhuma oportunidade nesta leitura</td></tr>'
    err_rows = ''.join(
        f'<li>{esc(e.get("strategy_key"))} · {esc(e.get("symbol"))} · {esc(e.get("reason"))}</li>'
        for e in (data.get('collect_errors') or [])
        if isinstance(e, dict)
    )
    skip_rows = ''.join(
        f'<li>{esc(s.get("symbol"))} · {esc(s.get("reason"))}</li>'
        for s in (data.get('skipped') or [])
        if isinstance(s, dict)
    )
    errors_html = f'<ul>{err_rows}</ul>' if err_rows else '<p class="muted">Nenhum erro de coleta.</p>'
    skip_html = f'<ul>{skip_rows}</ul>' if skip_rows else ''
    reject_html = ''
    if not opps:
        reject_html = _n102_native_rejections_section_html(data.get('rejections'))
    meta = (
        f'<p class="muted">as_of={esc(data.get("as_of_utc") or "—")} · '
        f'registrado={esc(data.get("recorded_at_utc") or "—")}</p>'
    )
    return (
        '<section class="panel-section"><h2>Oportunidades nativas</h2>'
        f'{meta}'
        '<table><thead><tr><th>Estratégia</th><th>Símbolo</th><th>Lado</th>'
        '<th>Entrada</th><th>Stop</th><th>Alvo</th></tr></thead>'
        f'<tbody>{rows}</tbody></table>'
        f'{reject_html}'
        '<h3>Erros de coleta</h3>'
        f'{errors_html}'
        + (f'<h3>Ignorados no scan</h3>{skip_html}' if skip_html else '')
        + '</section>'
    )


def _n101_funnel_decision_cell(decided: dict[str, Any]) -> str:
    if not isinstance(decided, dict):
        return '—'
    code = str(decided.get('reject_code') or '').strip()
    if code:
        return esc(code)
    status = str(decided.get('status') or '').strip()
    return esc(status) if status else '—'


def _n101_funnel_fill_label(fill_status: str, broker_id: str) -> str:
    fill = str(fill_status or '').strip().lower()
    broker = str(broker_id or '').strip()
    if fill == 'filled':
        return 'preenchida'
    if fill == 'queued_intent' and not broker:
        return 'enfileirada (não enviada)'
    if fill:
        return esc(fill_status)
    return '—'


def _n101_funnel_sent_cell(broker_id: str, fill_status: str) -> str:
    broker = str(broker_id or '').strip()
    if broker:
        return esc(broker)
    fill = str(fill_status or '').strip().lower()
    if fill == 'queued_intent':
        return '—'
    return '—'


def _n101_funnel_row_html(row: dict[str, Any]) -> str:
    suggested = row.get('suggested') if isinstance(row.get('suggested'), dict) else {}
    sug = (
        f'{esc(suggested.get("entry"))} / {esc(suggested.get("stop"))} / '
        f'{esc(suggested.get("target"))}'
    )
    decided = row.get('decided') if isinstance(row.get('decided'), dict) else {}
    broker = str(row.get('broker_order_id') or '')
    fill_raw = str(row.get('fill_status') or '')
    fill_lbl = _n101_funnel_fill_label(fill_raw, broker)
    pnl = row.get('result_pnl_usd')
    pnl_show = '—' if pnl is None or pnl == '' else esc(pnl)
    return (
        f'<tr><td>{esc(row.get("kind"))}</td>'
        f'<td class="mono">{esc(row.get("strategy_key"))}</td>'
        f'<td>{esc(row.get("symbol"))}</td>'
        f'<td>{esc(_trade_side_label(row.get("side")))}</td>'
        f'<td>{sug}</td>'
        f'<td>{_n101_funnel_decision_cell(decided)}</td>'
        f'<td>{_n101_funnel_sent_cell(broker, fill_raw)}</td>'
        f'<td>{fill_lbl}</td>'
        f'<td>{pnl_show}</td></tr>'
    )


def _n101_validation_funnel_html(rows: list[Any] | None) -> str:
    items = rows if isinstance(rows, list) else []
    body_rows = ''.join(_n101_funnel_row_html(r) for r in items if isinstance(r, dict))
    if not body_rows:
        body_rows = '<tr><td colspan="9">Nenhuma linha no funil nesta leitura.</td></tr>'
    return (
        '<section class="panel-section"><h2>Funil de validação</h2>'
        '<p class="muted">Sugestão → decisão → envio na corretora → status de fill. '
        'Sugestão sem fill confirmado não conta como executada.</p>'
        '<table><thead><tr><th>Origem</th><th>Estratégia</th><th>Símbolo</th><th>Lado</th>'
        '<th>Sugestão</th><th>Decisão</th><th>Enviado</th><th>Fill</th><th>Resultado USD</th>'
        '</tr></thead>'
        f'<tbody>{body_rows}</tbody></table></section>'
    )


def _n101_risk_limits_usd_inputs_html(data: dict[str, Any], dis: str) -> str:
    trade = _n101_usd_field_value(data, 'max_loss_per_trade_usd')
    daily = _n101_usd_field_value(data, 'max_daily_loss_usd')
    weekly = _n101_usd_field_value(data, 'max_weekly_loss_usd')
    agg = _n101_usd_field_value(data, 'max_aggregate_risk_usd')
    prod = _n101_usd_field_value(data, 'prodigy_risk_usd')
    return (
        '<label>Perda máxima por operação (USD) '
        f'<input name="max_risk_per_trade_usd" type="number" step="any" value="{trade}"{dis}></label>'
        '<label>Perda diária máxima (USD) '
        f'<input name="max_daily_loss_usd" type="number" step="any" value="{daily}"{dis}></label>'
        '<label>Perda semanal máxima (USD) '
        f'<input name="max_weekly_loss_usd" type="number" step="any" value="{weekly}"{dis}></label>'
        '<label>Risco agregado máximo (USD) '
        f'<input name="max_aggregate_risk_usd" type="number" step="any" value="{agg}"{dis}></label>'
        '<label>Risco Prodígio (USD) '
        f'<input name="prodigy_risk_usd" type="number" step="any" value="{prod}"{dis}></label>'
    )


def render_central_page(data: dict[str, Any], triggers: dict[str, Any] | None) -> str:
    flags = (triggers or {}).get('control_flags') or {}
    markets = (triggers or {}).get('market_controls') or []
    strips_html, strip_scripts = _operator_strips_html(triggers)
    cards = ''.join(
        f'<div class="card"><small class="muted">{esc(label)}</small>'
        f'<div class="mono"><strong>{esc(flags.get(key, "—"))}</strong></div></div>'
        for label, key in (
            ('Capital (centavos)', 'capital_cents'),
            ('Risco por operação', 'max_risk_per_trade_cents'),
            ('Posições abertas máx.', 'max_open_positions'),
            ('Risco agregado', 'max_aggregate_risk_cents'),
            ('Perda diária', 'max_daily_loss_cents'),
            ('Perda semanal', 'max_weekly_loss_cents'),
        )
    )
    market_rows = ''.join(
        f'<tr><td>{esc(m.get("market"))}</td><td>{"sim" if m.get("operation_on") else "não"}</td></tr>'
        for m in markets
    )
    recent = (data.get('signals') or [])[:5]
    sig_rows = ''.join(
        f'<tr><td>{esc(s.get("origin"))}</td><td>{esc(s.get("symbol"))}</td>'
        f'<td>{esc(s.get("destination"))}</td><td>{esc(s.get("reject_reason") or "—")}</td></tr>'
        for s in recent
    ) or '<tr><td colspan="4">Sem sinais recentes</td></tr>'
    copy = data.get('copy') if isinstance(data.get('copy'), dict) else {}
    demo_loop = _demo_loop_status_html(copy)
    paper_obs = _paper_observability_html(data.get('paper_observability'))
    op_banner = _demo_operational_banner_html(data.get('demo_operational_status'))
    n101_limits = _n101_risk_limits_form_html(
        data.get('risk_limits_view'),
        triggers,
        data,
    )
    structure_note = _n102_structure_params_notice_html(
        data.get('structure_params_unset') is True,
        data.get('structure_params_missing'),
    )
    fx_block = _n102_fx_quote_block_html(data.get('fx_quote'))
    body = (
        f'{strips_html}'
        f'{op_banner}'
        f'{_n101_us_sale_audit_html(data.get("paper_readiness"), data.get("paper_audit_timestamp_utc"))}'
        f'{_n101_timesfm_queue_notice(data.get("timesfm_auto_queue"))}'
        f'{structure_note}'
        f'{fx_block}'
        f'{n101_limits}'
        f'{paper_obs}'
        f'{demo_loop}'
        f'{_platform_health_block(data.get("platform_health"), last_tradingview_received_at=data.get("last_tradingview_received_at"))}'
        f'{_n101_native_board_html(data.get("native_board"))}'
        f'{_n101_validation_funnel_html(data.get("validation_funnel"))}'
        f'<div style="display:grid;grid-template-columns:repeat(auto-fit,minmax(180px,1fr));gap:8px">{cards}</div>'
        f'<h2>Mercados</h2><table><tbody>{market_rows}</tbody></table>'
        f'<h2>Sinais recentes</h2><table><tbody>{sig_rows}</tbody></table>'
        f'<p><a href="/sinais">Ver todos os sinais</a></p>'
        f'{_deferred_signals_section_html(data.get("deferred_signals"))}'
    )
    body = f'{_workflow_steps_html("central")}{body}'
    return _wrap_panel_page(
        title='Central',
        active='central',
        page_title='Central',
        subtitle='Overview · conta paper, gates e freio. Broker demo; live desligado.',
        body=body,
        scripts=strip_scripts,
    )


def _paper_observability_html(obs: dict[str, Any] | None) -> str:
    if not isinstance(obs, dict):
        return ''
    demo = 'ligada' if obs.get('demo_operation_on') else 'desligada'
    kill = 'ativo' if obs.get('kill_switch_on') else 'liberado'
    queue = obs.get('tv_queue') if isinstance(obs.get('tv_queue'), dict) else {}
    pending = int(queue.get('pending_count') or 0)
    dest = obs.get('signal_destinations') if isinstance(obs.get('signal_destinations'), dict) else {}
    blocked = int(dest.get('blocked') or 0)
    queued = int(dest.get('queue') or 0)
    orders = int(dest.get('order') or 0)
    open_n = int(obs.get('open_orders_count') or 0)
    status_counts = obs.get('open_order_status_counts')
    if not isinstance(status_counts, dict):
        status_counts = {}
    panel_qi = int(status_counts.get('queued_intent') or 0)
    ledger = obs.get('ledger') if isinstance(obs.get('ledger'), dict) else {}
    ledger_on = ledger.get('ledger_connected') is True
    ledger_qi = int(ledger.get('paper_queued_intent') or 0) if ledger_on else None
    ledger_fills = int(ledger.get('paper_fills') or 0) if ledger_on else None
    loop = obs.get('demo_loop_status') if isinstance(obs.get('demo_loop_status'), dict) else {}
    enq = loop.get('enqueued')
    loop_bit = f' · último ingest enfileirados={enq}' if enq is not None else ''
    ledger_bit = ''
    if ledger_on and ledger_qi is not None and ledger_fills is not None:
        ledger_bit = (
            f' · ledger queued_intent <strong>{ledger_qi}</strong>'
            f' · fills <strong>{ledger_fills}</strong>'
        )
    elif not ledger_on:
        ledger_bit = ' · ledger indisponível'
    return (
        '<p class="muted paper-observability" role="status">'
        f'<strong>Caminho paper (leitura):</strong> demo <strong>{esc(demo)}</strong> · '
        f'freio <strong>{esc(kill)}</strong> · fila TV pendente <strong>{pending}</strong> · '
        f'abertas no painel <strong>{open_n}</strong>'
        f' (queued_intent {panel_qi})'
        f'{ledger_bit}'
        f' · sinais: bloqueado {blocked} · fila {queued} · ordem {orders}'
        f'{esc(loop_bit)}. <strong>queued_intent ≠ fill</strong>; live desligado.</p>'
    )


def _orders_activity_banner(bundle: dict[str, Any]) -> str:
    history = bundle.get('order_history') or []
    open_orders = bundle.get('open_orders') or []
    recent: list[dict[str, Any]] = []
    for row in list(open_orders) + list(history):
        if isinstance(row, dict):
            recent.append(row)
        if len(recent) >= 5:
            break
    if not recent:
        return (
            '<p class="muted" role="status">'
            'Nenhuma ordem paper recente. Laço demo ativo não garante fill.</p>'
        )
    lines = []
    for row in recent:
        sym = row.get('symbol') or '—'
        st = row.get('status') or row.get('paper_status') or '—'
        strat = row.get('strategy_key') or '—'
        lines.append(f'{sym} · {st} · {strat}')
    return (
        '<p class="muted" role="status"><strong>Atividade paper recente:</strong> '
        f'{esc("; ".join(lines))}</p>'
    )


def _queued_intent_notice_html(open_orders: list[dict[str, Any]]) -> str:
    queued_rows = [
        o for o in open_orders
        if isinstance(o, dict) and str(o.get('status') or o.get('paper_status') or '') == 'queued_intent'
    ]
    if not queued_rows:
        return ''
    preview = '; '.join(
        f'{o.get("symbol") or "—"} ({o.get("strategy_key") or "—"})'
        for o in queued_rows[:5]
    )
    extra = f' (+{len(queued_rows) - 5})' if len(queued_rows) > 5 else ''
    return (
        '<p class="warn" role="status">'
        '<strong>queued_intent (Gate B):</strong> intenção na fila paper — '
        'não é fill nem confirmação na corretora. '
        f'{esc(preview)}{esc(extra)}</p>'
    )


def render_orders_page(bundle: dict[str, Any]) -> str:
    activity = _orders_activity_banner(bundle)
    paper_obs = _paper_observability_html(bundle.get('paper_observability'))
    open_orders = bundle.get('open_orders') or []
    qi_notice = _queued_intent_notice_html(open_orders)
    rows = ''.join(
        f'<tr><td class="mono">{esc(o.get("client_order_id") or "—")}</td>'
        f'<td>{esc(o.get("symbol"))}</td><td>{esc(_trade_side_label(o.get("side")))}</td>'
        f'<td>{esc(o.get("status"))}</td><td>{esc(o.get("broker_status") or o.get("paper_status") or "—")}</td>'
        f'<td class="mono">{esc(o.get("remaining_qty") or o.get("entry_qty") or "—")}</td>'
        f'<td>{esc(o.get("strategy_key") or "—")}</td></tr>'
        for o in bundle.get('open_orders') or []
    ) or '<tr><td colspan="7">Nenhuma ordem aberta no paper.</td></tr>'
    body = (
        f'{paper_obs}'
        f'{qi_notice}'
        f'{activity}'
        '<table><thead><tr><th>ID cliente</th><th>Ativo</th><th>Lado</th><th>Status</th>'
        '<th>Corretora</th><th>Qtd rest.</th><th>Estratégia</th></tr></thead>'
        f'<tbody>{rows}</tbody></table>'
    )
    body = f'{_workflow_steps_html("ordens")}{body}'
    return _wrap_panel_page(
        title='Ordens',
        active='ordens',
        page_title='Ordens',
        subtitle='Trader · ordens abertas no paper (leitura). Live desligado.',
        body=body,
    )


def render_history_page(bundle: dict[str, Any]) -> str:
    label = esc(PERFORMANCE_LABEL_GROSS)
    rows = ''.join(
        f'<tr><td class="mono">{esc(h.get("client_order_id") or "—")}</td>'
        f'<td>{esc(h.get("symbol"))}</td><td>{esc(_trade_side_label(h.get("side")))}</td>'
        f'<td class="mono">{esc(h.get("realized_gross_pnl_usd") or "—")}</td>'
        f'<td>{label}</td><td>{esc(h.get("strategy_key") or "—")}</td></tr>'
        for h in bundle.get('order_history') or []
    ) or '<tr><td colspan="6">Nenhum fill confirmado no histórico.</td></tr>'
    body = (
        '<table><thead><tr><th>ID cliente</th><th>Ativo</th><th>Lado</th><th>Resultado</th>'
        f'<th>Rótulo</th><th>Estratégia</th></tr></thead><tbody>{rows}</tbody></table>'
    )
    body = f'{_workflow_steps_html("historico")}{body}'
    return _wrap_panel_page(
        title='Histórico',
        active='historico',
        page_title='Histórico',
        subtitle='Journal · só fills confirmados; fila/HTTP não contam.',
        body=body,
    )


def _backtest_last_summary_html(last: dict[str, Any] | None) -> str:
    if not last:
        return '<p class="muted">Nenhum backtest executado neste painel ainda.</p>'
    status = esc(str(last.get('status') or '—'))
    ran = esc(str(last.get('ran_at_utc') or '—'))
    decisions = esc(str(last.get('decision_count', '—')))
    symbols = esc(str(last.get('universe_symbols', '—')))
    return (
        f'<p class="muted">Última execução: <span class="mono">{ran}</span> · '
        f'status <strong>{status}</strong> · decisões {decisions} · '
        f'universo {symbols} símbolos · <code>orders_sent=0</code></p>'
        f'<pre id="backtest-last-json" class="mono" style="font-size:12px;overflow:auto">'
        f'{esc(json.dumps(last, ensure_ascii=False, indent=2))}</pre>'
    )


def render_backtest_page(bundle: dict[str, Any]) -> str:
    last = bundle.get('backtest') if isinstance(bundle.get('backtest'), dict) else None
    last_html = _backtest_last_summary_html(last)
    body = (
        f'{_workflow_steps_html("backtest")}'
        '<section class="card">'
        '<h2>Backtest (research)</h2>'
        '<p class="muted">RoboQuant <code>run(feed, strategy)</code> — adaptado. '
        'Reusa <code>v4_run_once.build</code>; sem fill.</p>'
        '<form class="form-grid" id="backtest-form" action="#" method="post">'
        '<label>Período (dias, pesquisa)'
        '<input type="number" id="period_days" name="period_days" value="30" '
        'min="1" max="365" aria-describedby="bt-hint"></label>'
        '<label>Modo'
        '<select id="backtest-mode" name="mode">'
        '<option value="feed_strategy">Feed + catálogo (estratégias internas)</option>'
        '<option value="pearl_provider">Provedor pérola (metadado apenas)</option>'
        '</select></label>'
        '<button type="submit" class="btn btn-primary">Executar backtest</button>'
        '</form>'
        '<div id="backtest-feedback" class="inline-alert" hidden aria-live="polite"></div>'
        '<p id="bt-hint" class="muted">Persiste em <code>backtest_runs/last.json</code>. '
        'Feeds offline → status parcial é esperado.</p>'
        '<h3>Último resultado</h3>'
        f'{last_html}'
        '<p><a class="nav-link" style="display:inline;padding:0" href="/sinais">← Voltar ao Feed</a></p>'
        '</section>'
    )
    return _wrap_panel_page(
        title='Backtest',
        active='backtest',
        page_title='Backtest',
        subtitle='Research-only — não é fill nem promessa de lucro.',
        research_banner=(
            '<aside class="research-banner">Backtest — pesquisa. '
            'Resultado não autoriza ordem.</aside>'
        ),
        body=body,
        scripts=_BACKTEST_RUN_SCRIPT,
    )


def _strategy_phase_label(phase: Any) -> str:
    raw = str(phase or '')
    return _STRATEGY_PHASE_LABELS.get(raw, raw)


def _tip_label_pt(label: Any) -> str:
    raw = str(label or '')
    return _TIP_LABEL_PT.get(raw, raw)


def _analise_google_body(block: dict[str, Any]) -> str:
    status = str(block.get('timesfm_status') or 'UNAVAILABLE')
    if status != 'OK':
        reason = block.get('operator_reason') or 'modelo ou dependência ausente.'
        return (
            f'<p class="warn">{esc(_N43_UNAVAILABLE_MAIN)}</p>'
            f'<p class="muted">Motivo: {esc(reason)}</p>'
        )
    tips = block.get('tips') or []
    if not tips:
        return f'<p class="muted">{esc(_N43_EMPTY_TIPS)}</p>'
    rows = ''.join(
        f'<tr><td>{esc(_tip_label_pt(t.get("label")))}</td>'
        f'<td>{esc(t.get("summary") or "—")}</td></tr>'
        for t in tips
    )
    return (
        '<table><thead><tr><th>Rótulo</th><th>Resumo</th></tr></thead>'
        f'<tbody>{rows}</tbody></table>'
    )


def _timesfm_disclaimer(settings: dict[str, Any]) -> str:
    minimum = (settings or {}).get('min_criteria')
    if minimum is None:
        return (
            'TimesFM anota critérios atendidos e não recusa ordem enquanto o mínimo estiver vazio. '
            'Fonte de sinal só enfileira com interruptor ligado, passando pelos mesmos portões.'
        )
    return (
        'Mínimo de critérios armado: ordens com contagem abaixo do mínimo não entram na fila paper. '
        'Fonte de sinal usa os mesmos critérios e portões.'
    )


def _symbols_without_forecast_count(block: dict[str, Any]) -> int:
    scan = block.get('scan') if isinstance(block.get('scan'), dict) else {}
    skipped = scan.get('skipped')
    if isinstance(skipped, list):
        return len([s for s in skipped if s])
    totals = {}
    if isinstance(block.get('agreement_counts'), dict):
        totals = block['agreement_counts'].get('totals') or {}
    if isinstance(totals, dict):
        try:
            return int(totals.get('sem_previsao') or 0)
        except (TypeError, ValueError):
            return 0
    return 0


def _suggestion_strength(row: dict[str, Any]) -> float:
    try:
        band = float(row.get('band_pct'))
        move = abs(float(row.get('expected_move_pct')))
        return move / band if band > 0 else 0.0
    except (TypeError, ValueError):
        return 0.0


def _rank_forecast_suggestions(block: dict[str, Any]) -> list[dict[str, Any]]:
    scan = block.get('scan') if isinstance(block.get('scan'), dict) else {}
    rows = [r for r in (scan.get('forecasts') or []) if isinstance(r, dict)]
    if not rows:
        return []
    settings = block.get('settings') if isinstance(block.get('settings'), dict) else {}
    operation = block.get('operation') if isinstance(block.get('operation'), dict) else {}
    dash_root = None
    raw_dash = block.get('dashboard_root')
    if raw_dash:
        dash_root = Path(str(raw_dash))
    try:
        from timesfm_criteria import score_timesfm_suggestion  # noqa: PLC0415
    except ImportError:
        return []
    ranked: list[tuple[int, float, dict[str, Any], dict[str, Any]]] = []
    for row in rows:
        scored = score_timesfm_suggestion(
            row,
            scan_rows=rows,
            settings=settings,
            operation=operation or {'min_reward_risk': 2.0},
            as_of=scan.get('as_of'),
            dashboard_root=dash_root,
        )
        ranked.append((int(scored.get('x') or 0), _suggestion_strength(row), row, scored))
    ranked.sort(key=lambda item: (-item[0], -item[1]))
    return [
        {
            'symbol': row.get('symbol'),
            'market': row.get('market'),
            'scored': scored,
            'strength': strength,
        }
        for _x, strength, row, scored in ranked
    ]


_CRITERIA_COUNT_HEADER = 'Critérios (atendidos/total (não se aplicam))'
_CRITERIA_TABLE_LEGEND = (
    'Atendidos/total (não se aplicam). '
    'Detalhe: atendido, não atendido ou não se aplica.'
)


def _criteria_detail_pt(scored: dict[str, Any]) -> str:
    raw_items = scored.get('items') or []
    items = [it for it in raw_items if isinstance(it, dict)]
    if not items:
        return '—'
    try:
        from timesfm_criteria import format_criteria_detail_pt  # noqa: PLC0415

        return format_criteria_detail_pt(items)
    except ImportError:
        return '—'


def _suggestion_side_label_pt(direction: Any) -> str:
    d = str(direction or 'flat').lower()
    if d == 'down':
        return 'Venda (SHORT)'
    if d == 'up':
        return 'Compra (LONG)'
    return '—'


def _forecast_rows_by_symbol(block: dict[str, Any]) -> dict[str, dict[str, Any]]:
    scan = block.get('scan') if isinstance(block.get('scan'), dict) else {}
    out: dict[str, dict[str, Any]] = {}
    for row in scan.get('forecasts') or []:
        if isinstance(row, dict) and row.get('symbol'):
            out[str(row['symbol']).upper()] = row
    return out


def _candidate_by_symbol(block: dict[str, Any]) -> dict[str, dict[str, Any]]:
    out: dict[str, dict[str, Any]] = {}
    for row in block.get('candidates') or []:
        if isinstance(row, dict) and row.get('symbol'):
            out[str(row['symbol']).upper()] = row
    return out


def _suggestion_motivo_cell(block: dict[str, Any], symbol: Any) -> tuple[str, str]:
    cand = _candidate_by_symbol(block).get(str(symbol).upper())
    if not cand:
        return '—', '—'
    reason = _criteria_reason_pt(cand.get('reason'))
    if cand.get('eligible'):
        text = 'elegível' if reason == 'elegível' else f'elegível · {reason}'
    else:
        text = f'não elegível · {reason}'
    return text, text


def _suggestion_direction_base(forecast: dict[str, Any]) -> dict[str, Any] | None:
    direction = str(forecast.get('direction') or 'flat').lower()
    if direction not in ('up', 'down'):
        return None
    side = 'sell' if direction == 'down' else 'buy'
    entry_raw = forecast.get('ticket_entry')
    if entry_raw is None:
        entry_raw = forecast['last_close']
    return {
        'side': side,
        'side_label': _suggestion_side_label_pt(direction),
        'entry': round(float(entry_raw), 2),
    }


def _suggestion_ticket_priced(
    forecast: dict[str, Any],
    base: dict[str, Any],
    *,
    dashboard_root: Path | None,
    fx: float,
) -> dict[str, Any]:
    from timesfm_scan import size_with_upstream  # noqa: PLC0415

    qty, err = size_with_upstream(
        forecast,
        fx=fx,
        dashboard_root=dashboard_root,
    )
    if qty is None:
        return {'disabled': True, 'block_reason': err or 'NO_SIZE'}
    stop_raw = forecast.get('ticket_stop')
    target_raw = forecast.get('ticket_target')
    if stop_raw is None or target_raw is None:
        return {'disabled': True, 'block_reason': 'NO_STRUCTURE'}
    stop = float(stop_raw)
    target = float(target_raw)
    entry_raw = forecast.get('ticket_entry')
    if entry_raw is None:
        entry_raw = forecast['last_close']
    entry = float(entry_raw)
    from gate_b_risk import reward_risk_ratio_cents  # noqa: PLC0415

    rr = float(reward_risk_ratio_cents(entry, stop, target))
    return {
        'stop': round(stop, 2),
        'target': round(target, 2),
        'rr': round(rr, 2),
        'qty': int(qty),
        'disabled': False,
    }


def _suggestion_ticket_fields(
    block: dict[str, Any],
    *,
    symbol: str,
    forecast: dict[str, Any] | None,
) -> dict[str, Any]:
    dash = block.get('dashboard_root')
    root = Path(str(dash)) if dash else None
    if forecast is None:
        return {'disabled': True, 'block_reason': 'NO_STRUCTURE'}
    from timesfm_scan import apply_orb_ticket_overlay  # noqa: PLC0415

    forecast = apply_orb_ticket_overlay(dict(forecast), root)
    base = _suggestion_direction_base(forecast)
    if base is None:
        return {'disabled': True, 'block_reason': 'NOT_DIRECTIONAL'}
    from timesfm_scan import _fx_from_env, suggestion_ticket_block_reason  # noqa: PLC0415

    block = suggestion_ticket_block_reason(root, forecast)
    queue_only_block = block == 'STRUCTURE_QUEUE_DISABLED'
    if block is not None and not queue_only_block:
        return {**base, 'disabled': True, 'block_reason': block}
    fx, _fx_err = _fx_from_env()
    if fx is None:
        return {**base, 'disabled': True, 'block_reason': 'FX_MISSING'}
    try:
        priced = _suggestion_ticket_priced(
            forecast,
            base,
            dashboard_root=root,
            fx=float(fx),
        )
        out: dict[str, Any] = {**base, **priced}
        if out.get('disabled') and not out.get('block_reason'):
            out['block_reason'] = 'NO_SIZE'
        if queue_only_block:
            out['disabled'] = True
            out['block_reason'] = block
        return out
    except Exception as exc:
        return {**base, 'disabled': True, 'block_reason': f'SIZE_ERROR:{type(exc).__name__}'}


def _suggestion_price_columns(ticket: dict[str, Any]) -> tuple[Any, ...]:
    lado = ticket.get('side_label') or '—'
    entrada = ticket.get('entry', '—')
    if ticket.get('disabled'):
        return lado, entrada, '—', '—', '—', '—'
    return (
        lado,
        entrada,
        ticket.get('stop', '—'),
        ticket.get('target', '—'),
        ticket.get('rr', '—'),
        ticket.get('qty', '—'),
    )


def _suggestion_table_html(
    items: list[dict[str, Any]],
    *,
    table_attr: str,
    title: str,
    block: dict[str, Any],
    sit_index: dict[tuple[str, str], str] | None = None,
) -> str:
    if not items:
        return ''
    forecasts = _forecast_rows_by_symbol(block)
    index = sit_index if sit_index is not None else {}
    body_rows = []
    for item in items:
        sym = str(item.get('symbol') or '')
        scored = item.get('scored') or {}
        label = scored.get('count_label') or scored.get('criteria_met') or '0/0'
        crit = _criteria_detail_pt(scored)
        forecast = forecasts.get(sym.upper())
        ticket = _suggestion_ticket_fields(block, symbol=sym, forecast=forecast)
        motivo, motivo_title = _suggestion_motivo_cell(block, sym)
        dash_cell = '—'
        if ticket.get('side'):
            try:
                from panel_ops_data import timesfm_execute_situation_from_index  # noqa: PLC0415

                dash_cell = timesfm_execute_situation_from_index(
                    index,
                    symbol=sym,
                    side=str(ticket.get('side')),
                )
            except Exception:
                dash_cell = '—'
        price_cells = _suggestion_price_columns(ticket)
        disabled = ' disabled' if ticket.get('disabled', True) else ''
        btn_title = ''
        if ticket.get('disabled') and ticket.get('block_reason'):
            btn_title = f' title="{esc(_criteria_reason_pt(ticket.get("block_reason")))}"'
        data_attrs = ''
        if not ticket.get('disabled'):
            data_attrs = (
                f' data-side-label="{esc(ticket["side_label"])}"'
                f' data-entry="{esc(ticket["entry"])}"'
                f' data-stop="{esc(ticket["stop"])}"'
                f' data-target="{esc(ticket["target"])}"'
                f' data-qty="{esc(ticket["qty"])}"'
                f' data-rr="{esc(ticket["rr"])}"'
            )
        body_rows.append(
            f'<tr data-symbol="{esc(sym)}" data-criteria-x="{int(scored.get("x") or 0)}"{data_attrs}>'
            f'<td class="mono">{esc(sym)}</td>'
            f'<td>{esc(item.get("market"))}</td>'
            f'<td>{esc(price_cells[0])}</td>'
            f'<td class="mono">{esc(price_cells[1])}</td>'
            f'<td class="mono">{esc(price_cells[2])}</td>'
            f'<td class="mono">{esc(price_cells[3])}</td>'
            f'<td class="mono">{esc(price_cells[4])}</td>'
            f'<td class="mono">{esc(price_cells[5])}</td>'
            f'<td>{esc(label)}</td>'
            f'<td>{esc(round(float(item.get("strength") or 0), 4))}</td>'
            f'<td class="muted">{esc(crit)}</td>'
            f'<td title="{esc(motivo_title)}">{esc(motivo)}</td>'
            f'<td class="timesfm-situation">{esc(dash_cell)}</td>'
            f'<td><button type="button" class="btn-timesfm-execute"{disabled}{btn_title}>'
            'Executar ordem</button></td></tr>'
        )
    return (
        f'<h2>{esc(title)}</h2>'
        f'<table data-suggestion-table="{esc(table_attr)}"><thead><tr>'
        f'<th>Ativo</th><th>Mercado</th><th>Lado</th><th>Entrada</th><th>SL</th><th>TP</th>'
        f'<th>R:R</th><th>Quantidade</th><th>{esc(_CRITERIA_COUNT_HEADER)}</th>'
        '<th>Força</th><th>Detalhe</th><th>Motivo</th><th>Situação</th><th></th>'
        f'</tr></thead><tbody>{"".join(body_rows)}</tbody></table>'
        f'<p class="muted">{esc(_CRITERIA_TABLE_LEGEND)}</p>'
    )


def _timesfm_suggestion_tables(block: dict[str, Any]) -> str:
    ranked = _rank_forecast_suggestions(block)
    if not ranked:
        return '<p class="muted">Nenhuma sugestão com previsão na última varredura.</p>'
    sit_index: dict[tuple[str, str], str] = {}
    dash = block.get('dashboard_root')
    if dash:
        try:
            from panel_ops_data import build_timesfm_execute_situation_index  # noqa: PLC0415

            sit_index = build_timesfm_execute_situation_index(Path(str(dash)))
        except Exception:
            sit_index = {}
    primary = ranked[:10]
    rest = ranked[10:]
    parts = [
        _suggestion_table_html(
            primary,
            table_attr='primary',
            title='Sugestões — destaque (10)',
            block=block,
            sit_index=sit_index,
        ),
    ]
    if rest:
        parts.append(
            _suggestion_table_html(
                rest,
                table_attr='secondary',
                title='Demais sugestões',
                block=block,
                sit_index=sit_index,
            ),
        )
    else:
        skipped = _symbols_without_forecast_count(block)
        if skipped:
            parts.append(
                f'<p class="muted">{skipped} símbolos sem previsão nesta varredura.</p>'
            )
    parts.append(_timesfm_fx_missing_hint())
    parts.append(
        '<p class="muted">Na fila não é execução na corretora.</p>',
    )
    return ''.join(parts)


def _timesfm_fx_missing_hint() -> str:
    try:
        from timesfm_scan import _fx_from_env  # noqa: PLC0415

        fx, _err = _fx_from_env()
        if fx is not None:
            return ''
    except Exception:
        return ''
    return '<p class="muted">câmbio USD/BRL indisponível (FX_MISSING)</p>'


_TIMESFM_SETTINGS_SCRIPT = '''
async function saveOperationSettings(ev){
  ev.preventDefault();
  const form=document.getElementById('operation-settings-form');
  if(!form)return;
  const payload={
    target_r:form.target_r.value===''?2:Number(form.target_r.value),
    min_reward_risk:form.min_reward_risk.value===''?2:Number(form.min_reward_risk.value),
    risk_pct:form.risk_pct.value===''?null:Number(form.risk_pct.value),
    structure_detector:form.structure_detector.value===''?null:form.structure_detector.value,
    structure_pivot_bars:form.structure_pivot_bars.value===''?null:parseInt(form.structure_pivot_bars.value,10),
    structure_zigzag_m:form.structure_zigzag_m.value===''?null:Number(form.structure_zigzag_m.value),
    structure_atr_k:form.structure_atr_k.value===''?null:Number(form.structure_atr_k.value),
    structure_queue_enabled:form.structure_queue_enabled.checked,
    tb_pe_max:form.tb_pe_max.value===''?null:Number(form.tb_pe_max.value),
    tb_pb_max:form.tb_pb_max.value===''?null:Number(form.tb_pb_max.value),
    tb_dy_min:form.tb_dy_min.value===''?null:Number(form.tb_dy_min.value),
    tb_roe_min:form.tb_roe_min.value===''?null:Number(form.tb_roe_min.value),
    tb_net_debt_ebitda_max:form.tb_net_debt_ebitda_max.value===''?null:Number(form.tb_net_debt_ebitda_max.value),
    tb_net_debt_equity_max:form.tb_net_debt_equity_max.value===''?null:Number(form.tb_net_debt_equity_max.value),
    tb_dcf_discount_rate:form.tb_dcf_discount_rate.value===''?null:Number(form.tb_dcf_discount_rate.value),
    tb_dcf_growth:form.tb_dcf_growth.value===''?null:Number(form.tb_dcf_growth.value),
    tb_dcf_margin_of_safety:form.tb_dcf_margin_of_safety.value===''?null:Number(form.tb_dcf_margin_of_safety.value),
    tb_history_window:form.tb_history_window.value===''?null:form.tb_history_window.value.trim(),
    tb_history_min_points:form.tb_history_min_points.value===''?null:parseInt(form.tb_history_min_points.value,10),
    tb_history_stat:form.tb_history_stat.value===''?null:form.tb_history_stat.value,
    tb_history_discount:form.tb_history_discount.value===''?null:Number(form.tb_history_discount.value)};
  const res=await fetch('/api/operation/settings',{
    method:'POST',headers:{'Content-Type':'application/json'},credentials:'same-origin',
    body:JSON.stringify(payload)});
  if(res.status===401){location.href='/login';return;}
  if(!res.ok){alert('Não foi possível salvar operação.');return;}
  location.reload();
}
async function saveTimesfmCriteria(ev){
  ev.preventDefault();
  const form=document.getElementById('criteria-settings-form');
  if(!form)return;
  const payload={
    min_criteria:form.min_criteria.value===''?null:parseInt(form.min_criteria.value,10),
    criteria_mode:form.criteria_mode.value,
    momentum_vote_on:form.momentum_vote_on.checked};
  const res=await fetch('/api/timesfm/settings',{
    method:'POST',headers:{'Content-Type':'application/json'},credentials:'same-origin',
    body:JSON.stringify(payload)});
  if(res.status===401){location.href='/login';return;}
  if(!res.ok){alert('Não foi possível salvar critérios.');return;}
  location.reload();
}
async function saveTimesfmSettings(ev){
  ev.preventDefault();
  const form=document.getElementById('timesfm-settings-form');
  if(!form)return;
  const payload={
    signal_source_on:form.signal_source_on.checked,
    min_expected_move_pct:form.min_move.value===''?null:Number(form.min_move.value),
    max_band_pct:form.max_band.value===''?null:Number(form.max_band.value),
    max_symbols:form.max_symbols.value===''?null:parseInt(form.max_symbols.value,10)};
  const res=await fetch('/api/timesfm/settings',{
    method:'POST',headers:{'Content-Type':'application/json'},credentials:'same-origin',
    body:JSON.stringify(payload)});
  if(res.status===401){location.href='/login';return;}
  if(!res.ok){alert('Não foi possível salvar.');return;}
  location.reload();
}
document.getElementById('operation-settings-form')?.addEventListener('submit',saveOperationSettings);
document.getElementById('criteria-settings-form')?.addEventListener('submit',saveTimesfmCriteria);
document.getElementById('timesfm-settings-form')?.addEventListener('submit',saveTimesfmSettings);
'''

_TIMESFM_EXECUTE_SCRIPT = '''
function timesfmConfirmLine(label,value){
  return label+': '+value;
}
async function timesfmExecuteRow(btn){
  const tr=btn.closest('tr');
  if(!tr||btn.disabled)return;
  const lines=[
    timesfmConfirmLine('Lado',tr.dataset.sideLabel),
    timesfmConfirmLine('Entrada',tr.dataset.entry),
    timesfmConfirmLine('SL',tr.dataset.stop),
    timesfmConfirmLine('TP',tr.dataset.target),
    timesfmConfirmLine('Quantidade',tr.dataset.qty),
    timesfmConfirmLine('R:R',tr.dataset.rr)];
  if(!confirm(lines.join('\\n')))return;
  const symbol=tr.dataset.symbol;
  const res=await fetch('/api/timesfm/execute',{
    method:'POST',headers:{'Content-Type':'application/json'},credentials:'same-origin',
    body:JSON.stringify({symbol})});
  const cell=tr.querySelector('.timesfm-situation');
  if(res.status===401){location.href='/login';return;}
  let payload={};
  try{payload=await res.json();}catch(_e){payload={};}
  if(res.ok&&cell){
    cell.textContent=payload.label||'na fila';
    return;
  }
  if(cell){
    const code=payload.reject_code||'ERRO';
    cell.textContent='recusada: '+code;
  }
}
document.querySelectorAll('.btn-timesfm-execute').forEach(function(btn){
  btn.addEventListener('click',function(){timesfmExecuteRow(btn);});
});
'''


_CRITERIA_REASON_PT: dict[str, str] = {
    'CRITERIA_NOT_SET': 'critérios vazios: só sugestão',
    'STRUCTURE_PARAMS_UNSET': 'parâmetros de estrutura não definidos',
    'STRUCTURE_ATR_K_UNSET': 'folga ATR (K) não definida',
    'STRUCTURE_ZIGZAG_M_UNSET': 'múltiplo ATR do zigzag (M) não definido',
    'STRUCTURE_QUEUE_DISABLED': 'fila estrutural ainda não liberada',
    'NO_STRUCTURE': 'estrutura indisponível',
    'STOP_IN_MODEL_BAND': 'stop dentro da faixa do modelo',
    'STOP_TOO_TIGHT': 'stop curto demais',
    'REWARD_RISK_BELOW_MIN': 'relação abaixo do mínimo',
    'FX_MISSING': 'câmbio ausente',
    'NO_SIZE': 'tamanho recusado',
    'NOT_DIRECTIONAL': 'direção indefinida',
    'MARKET_NOT_PAPER': 'mercado fora do paper',
    'BELOW_MIN_MOVE': 'movimento abaixo do mínimo',
    'BAND_TOO_WIDE': 'faixa larga demais',
    'EXIT_COMPUTE_FAILED': 'não foi possível calcular a saída',
    'OK': 'elegível',
    'SEC_USER_AGENT_MISSING': 'agente da SEC não configurado',
    'MISSING_EPS': 'lucro por ação ausente',
    'PE_EPS_NOT_POSITIVE': 'lucro por ação não positivo',
    'MISSING_BOOK': 'patrimônio ausente',
    'MISSING_SHARES': 'ações em circulação ausentes',
    'MISSING_DIVIDEND': 'dividendo ausente',
    'MISSING_ROE_INPUTS': 'dados de ROE incompletos',
    'ROE_EQUITY_NOT_POSITIVE': 'patrimônio não positivo para ROE',
    'MISSING_DEBT': 'dívida ausente',
    'MISSING_CASH': 'caixa ausente',
    'MISSING_EBITDA': 'EBITDA ausente',
    'MISSING_CASH_FLOW': 'fluxo de caixa ausente',
    'TB_PE_UNSET': 'corte de P/L não definido',
    'TB_PB_UNSET': 'corte de P/VP não definido',
    'TB_DY_UNSET': 'corte de dividendo não definido',
    'TB_ROE_UNSET': 'corte de ROE não definido',
    'TB_NET_DEBT_EBITDA_UNSET': 'corte de dívida líquida/EBITDA não definido',
    'TB_NET_DEBT_EQUITY_UNSET': 'corte de dívida líquida/patrimônio não definido',
    'TB_DCF_UNSET': 'parâmetros do DCF não definidos',
    'TB_DCF_MARGIN_INVALID': 'margem de segurança do DCF inválida',
    'TB_HISTORY_PARAMS_UNSET': 'parâmetros de história não definidos',
    'TB_HISTORY_DISCOUNT_INVALID': 'desconto de história inválido',
    'TB_HISTORY_INSUFFICIENT': 'história própria curta demais',
    'TB_PE_ABOVE_MAX': 'P/L acima do corte',
    'TB_PB_ABOVE_MAX': 'P/VP acima do corte',
    'TB_PE_ABOVE_OWN_HISTORY': 'P/L acima da história própria',
    'TB_PB_ABOVE_OWN_HISTORY': 'P/VP acima da história própria',
    'TB_DY_BELOW_MIN': 'dividendo abaixo do mínimo',
    'TB_ROE_BELOW_MIN': 'ROE abaixo do mínimo',
    'TB_NET_DEBT_EBITDA_ABOVE_MAX': 'dívida líquida/EBITDA acima do corte',
    'TB_NET_DEBT_EQUITY_ABOVE_MAX': 'dívida líquida/patrimônio acima do corte',
    'DCF_RATE_NOT_ABOVE_GROWTH': 'taxa de desconto não maior que o crescimento',
    'TB_DCF_ABOVE_VALUE': 'preço acima do valor do DCF',
    'TB_LONG_ONLY': 'esta estratégia só compra',
    'MARKET_FUNDAMENTALS_UNAVAILABLE': 'fundamentos indisponíveis para este mercado',
}

_DIRECTION_PT = {'up': 'alta', 'down': 'baixa', 'flat': 'lateral'}

_JOURNAL_STATUS_PT = {
    'QUEUED': 'na fila',
    'BLOCKED': 'recusada',
    'DEFERRED_UNTIL_OPEN': 'adiada para abertura',
}


def _criteria_reason_pt(reason: Any) -> str:
    raw = str(reason or '')
    return _CRITERIA_REASON_PT.get(raw, raw)


def _direction_label_pt(direction: Any) -> str:
    raw = str(direction or '')
    return _DIRECTION_PT.get(raw, raw)


def _journal_status_pt(status: Any) -> str:
    raw = str(status or '')
    return _JOURNAL_STATUS_PT.get(raw, raw)


def _timesfm_forecasts_table(block: dict[str, Any]) -> str:
    scan = block.get('scan') if isinstance(block.get('scan'), dict) else {}
    rows_raw = scan.get('forecasts') or []
    as_of = esc(scan.get('as_of') or '—')
    if not rows_raw:
        return f'<p class="muted">Nenhuma previsão na última varredura ({as_of}).</p>'
    rows = ''.join(
        f'<tr><td class="mono">{esc(r.get("symbol"))}</td><td>{esc(r.get("market"))}</td>'
        f'<td class="mono">{esc(r.get("last_close"))}</td><td class="mono">{esc(r.get("point_end"))}</td>'
        f'<td>{esc(r.get("expected_move_pct"))}</td><td>{esc(r.get("band_pct"))}</td>'
        f'<td>{esc(_direction_label_pt(r.get("direction")))}</td><td class="mono">{as_of}</td></tr>'
        for r in rows_raw
        if isinstance(r, dict)
    )
    head = (
        '<table><thead><tr><th>Ativo</th><th>Mercado</th><th>Último</th>'
        '<th>Previsão fim</th><th>Movimento %</th><th>Faixa %</th><th>Direção</th><th>as_of</th>'
        '</tr></thead><tbody>'
    )
    table = f'{head}{rows}</tbody></table>'
    return (
        '<details class="timesfm-forecasts-dump">'
        f'<summary>Previsões TimesFM ({len(rows_raw)} símbolos)</summary>'
        f'{table}</details>'
    )


def _timesfm_candidates_table(block: dict[str, Any]) -> str:
    cand = block.get('candidates') or []
    if not cand:
        return '<h2>Candidatos de entrada</h2><p class="muted">Nenhum candidato na última varredura.</p>'
    def _price_cell(val: Any) -> str:
        return '—' if val is None else esc(val)

    rows = ''.join(
        f'<tr><td class="mono">{esc(c.get("symbol"))}</td><td>{esc(c.get("market"))}</td>'
        f'<td>{esc(_trade_side_label(c.get("intent_side")))}</td>'
        f'<td>{"sim" if c.get("eligible") else "não"}</td>'
        f'<td>{_price_cell(c.get("ticket_stop"))}</td>'
        f'<td>{_price_cell(c.get("ticket_target"))}</td>'
        f'<td>{_price_cell(c.get("reward_risk"))}</td>'
        f'<td>{esc(_criteria_reason_pt(c.get("reason")))}</td></tr>'
        for c in cand
        if isinstance(c, dict)
    )
    return (
        '<h2>Candidatos de entrada</h2>'
        '<table><thead><tr><th>Ativo</th><th>Mercado</th><th>Lado</th><th>Elegível</th>'
        '<th>Stop</th><th>Alvo</th><th>R:R</th><th>Motivo</th>'
        f'</tr></thead><tbody>{rows}</tbody></table>'
    )


def _timesfm_annotations_section(block: dict[str, Any]) -> str:
    ann = block.get('annotations') or []
    counts = block.get('agreement_counts') or {}
    totals = counts.get('totals') if isinstance(counts, dict) else {}
    if not isinstance(totals, dict):
        totals = {}
    summary = (
        f'concorda {totals.get("concorda", 0)} · discorda {totals.get("discorda", 0)} · '
        f'neutro {totals.get("neutro", 0)} · sem previsão {totals.get("sem_previsao", 0)}'
    )
    rows = ''.join(
        f'<tr><td class="mono">{esc(a.get("at"))}</td><td class="mono">{esc(a.get("file_id"))}</td>'
        f'<td>{esc(_journal_status_pt(a.get("status")))}</td><td>{esc(a.get("agreement"))}</td>'
        f'<td>{esc(a.get("criteria_met") or "—")}</td></tr>'
        for a in ann
        if isinstance(a, dict)
    ) or '<tr><td colspan="5">Nenhuma anotação recente.</td></tr>'
    return (
        '<h2>Anotações nas ordens</h2>'
        f'<p class="muted">{esc(summary)}</p>'
        '<table><thead><tr><th>Hora</th><th>Arquivo</th><th>Status</th><th>Concordância</th>'
        f'<th>{esc(_CRITERIA_COUNT_HEADER)}</th>'
        f'</tr></thead><tbody>{rows}</tbody></table>'
        f'<p class="muted">{esc(_CRITERIA_TABLE_LEGEND)}</p>'
    )


def _tb_settings_field_value(operation: dict[str, Any], key: str) -> str:
    val = operation.get(key)
    return '' if val is None else esc(val)


def _tb_fundamentals_fieldset(operation: dict[str, Any]) -> str:
    op = operation if isinstance(operation, dict) else {}
    stat = op.get('tb_history_stat')
    stat_empty = 'selected' if stat not in ('mean', 'median') else ''
    stat_mean = 'selected' if stat == 'mean' else ''
    stat_median = 'selected' if stat == 'median' else ''
    frac_hint = '<p class="muted">Percentuais e taxas em fração (1 = 100%).</p>'
    def num(name: str, label: str) -> str:
        return (
            f'<label>{label} '
            f'<input name="{name}" type="number" step="any" value="{_tb_settings_field_value(op, name)}">'
            '</label><br>'
        )
    return (
        '<fieldset class="tb-fundamentals-fieldset"><legend>Tá Barato — fundamentos</legend>'
        f'{frac_hint}'
        f'{num("tb_pe_max", "P/L máximo")}'
        f'{num("tb_pb_max", "P/VP máximo")}'
        f'{num("tb_dy_min", "Dividendo mínimo")}'
        f'{num("tb_roe_min", "ROE mínimo")}'
        f'{num("tb_net_debt_ebitda_max", "Dívida líquida/EBITDA máxima")}'
        f'{num("tb_net_debt_equity_max", "Dívida líquida/patrimônio máxima")}'
        f'{num("tb_dcf_discount_rate", "Taxa de desconto (DCF)")}'
        f'{num("tb_dcf_growth", "Crescimento (DCF)")}'
        f'{num("tb_dcf_margin_of_safety", "Margem de segurança (DCF)")}'
        '<p class="muted">História do próprio papel: janela de preço, mínimo de pontos anuais válidos, '
        'referência e desconto contra ela.</p>'
        '<label>Janela de preço histórico '
        f'<input name="tb_history_window" type="text" value="{_tb_settings_field_value(op, "tb_history_window")}">'
        '</label><br>'
        '<label>Pontos anuais mínimos '
        f'<input name="tb_history_min_points" type="number" step="1" '
        f'value="{_tb_settings_field_value(op, "tb_history_min_points")}"></label><br>'
        '<label>Estatístico da história '
        '<select name="tb_history_stat">'
        f'<option value="" {stat_empty}>não definido</option>'
        f'<option value="mean" {stat_mean}>média</option>'
        f'<option value="median" {stat_median}>mediana</option>'
        '</select></label><br>'
        f'{num("tb_history_discount", "Desconto contra a referência")}'
        '</fieldset><br>'
    )


def _operation_settings_form(block: dict[str, Any]) -> str:
    operation = block.get('operation') if isinstance(block.get('operation'), dict) else {}
    target_r = esc(operation.get('target_r') if operation.get('target_r') is not None else 2)
    min_rr = esc(operation.get('min_reward_risk') if operation.get('min_reward_risk') is not None else 2)
    risk_pct = '' if operation.get('risk_pct') is None else esc(operation.get('risk_pct'))
    detector = operation.get('structure_detector')
    sel_empty = '' if detector in ('fractal', 'zigzag') else 'selected'
    sel_fractal = 'selected' if detector == 'fractal' else ''
    sel_zigzag = 'selected' if detector == 'zigzag' else ''
    pivot = '' if operation.get('structure_pivot_bars') is None else esc(operation.get('structure_pivot_bars'))
    zz_m = '' if operation.get('structure_zigzag_m') is None else esc(operation.get('structure_zigzag_m'))
    atr_k = '' if operation.get('structure_atr_k') is None else esc(operation.get('structure_atr_k'))
    queue_on = '' if not operation.get('structure_queue_enabled') else 'checked'
    tb_fieldset = _tb_fundamentals_fieldset(operation)
    return (
        '<h2>Operação</h2>'
        '<form id="operation-settings-form">'
        '<label>Alvo (R) '
        f'<input name="target_r" type="number" step="any" value="{target_r}"></label><br>'
        '<label>Relação mínima '
        f'<input name="min_reward_risk" type="number" step="any" value="{min_rr}"></label><br>'
        '<label>Risco por operação (% equity paper, máx. 3) '
        f'<input name="risk_pct" type="number" step="any" min="0" max="3" value="{risk_pct}"></label><br>'
        '<label>Detector de estrutura '
        '<select name="structure_detector">'
        f'<option value="" {sel_empty}>não definido</option>'
        f'<option value="fractal" {sel_fractal}>fractal (pivô por barras)</option>'
        f'<option value="zigzag" {sel_zigzag}>zigzag (reversão por ATR)</option>'
        '</select></label><br>'
        '<label>Barras de pivô, só fractal (1h, cada lado) '
        f'<input name="structure_pivot_bars" type="number" step="1" value="{pivot}"></label><br>'
        '<label>Múltiplo ATR da reversão M, só zigzag '
        f'<input name="structure_zigzag_m" type="number" step="any" value="{zz_m}"></label><br>'
        '<label>Folga ATR (K) '
        f'<input name="structure_atr_k" type="number" step="any" value="{atr_k}"></label><br>'
        f'<label><input type="checkbox" name="structure_queue_enabled" {queue_on}> '
        'Liberar fila estrutural (paper)</label><br>'
        f'{tb_fieldset}'
        '<button type="submit" class="btn btn-outline">Salvar operação</button>'
        '</form>'
    )


def _criteria_settings_form(block: dict[str, Any]) -> str:
    settings = block.get('settings') if isinstance(block.get('settings'), dict) else {}
    min_crit = '' if settings.get('min_criteria') is None else esc(settings.get('min_criteria'))
    mode_val = str(settings.get('criteria_mode') or 'contagem')
    cont_sel = ' selected' if mode_val == 'contagem' else ''
    pct_sel = ' selected' if mode_val == 'percentual' else ''
    mom = '' if not settings.get('momentum_vote_on') else 'checked'
    return (
        '<h2>Critérios atendidos</h2>'
        '<form id="criteria-settings-form">'
        '<label>Mínimo '
        f'<input name="min_criteria" type="number" step="1" value="{min_crit}"></label><br>'
        '<label>Modo '
        f'<select name="criteria_mode"><option value="contagem"{cont_sel}>'
        'contagem</option>'
        f'<option value="percentual"{pct_sel}>'
        'percentual</option></select></label><br>'
        f'<label><input type="checkbox" name="momentum_vote_on" {mom}> '
        'Voto momentum (compra)</label><br>'
        '<p class="muted">Futuros fora da contagem: news_first, ta_barato, prodigy_15d, mean_reversion.</p>'
        '<button type="submit" class="btn btn-outline">Salvar critérios</button>'
        '</form>'
    )


def _timesfm_settings_form(block: dict[str, Any]) -> str:
    settings = block.get('settings') if isinstance(block.get('settings'), dict) else {}
    on = 'checked' if settings.get('signal_source_on') else ''
    min_move = '' if settings.get('min_expected_move_pct') is None else esc(settings.get('min_expected_move_pct'))
    max_band = '' if settings.get('max_band_pct') is None else esc(settings.get('max_band_pct'))
    max_sym = '' if settings.get('max_symbols') is None else esc(settings.get('max_symbols'))
    return (
        '<h2>Configuração TimesFM</h2>'
        '<h3>Fonte TimesFM</h3>'
        f'<p class="muted">{esc(_timesfm_disclaimer(settings))}</p>'
        '<form id="timesfm-settings-form">'
        f'<label><input type="checkbox" name="signal_source_on" {on}> '
        'Usar TimesFM como fonte de sinal (paper)</label><br>'
        '<label>Movimento mínimo previsto (%) '
        f'<input name="min_move" type="number" step="any" value="{min_move}"></label><br>'
        '<label>Faixa máxima (%) '
        f'<input name="max_band" type="number" step="any" value="{max_band}"></label><br>'
        '<label>Máx. ativos por varredura '
        f'<input name="max_symbols" type="number" step="1" value="{max_sym}"></label><br>'
        '<button type="submit" class="btn btn-outline">Salvar fonte</button>'
        '</form>'
    )


def render_analise_google_page(bundle: dict[str, Any]) -> str:
    block = bundle.get('timesfm') if isinstance(bundle.get('timesfm'), dict) else {}
    body = _analise_google_body(block)
    extra = ''.join([
        _timesfm_suggestion_tables(block),
        _timesfm_forecasts_table(block),
        _timesfm_annotations_section(block),
        _operation_settings_form(block),
        _criteria_settings_form(block),
        _timesfm_settings_form(block),
    ])
    page_body = f'{body}{extra}<p class="muted">{esc(_N43_FOOTER)}</p>'
    return _wrap_panel_page(
        title='Análise Google',
        active='analise_google',
        page_title='Análise Google',
        subtitle=_N43_SUBTITLE,
        research_banner=(
            f'<aside class="research-banner">{esc(_N43_SUBTITLE)}</aside>'
        ),
        body=page_body,
        scripts=_TIMESFM_SETTINGS_SCRIPT + _TIMESFM_EXECUTE_SCRIPT,
    )


def _timesfm_sinais_muted_line(block: dict[str, Any] | None) -> str:
    data = block if isinstance(block, dict) else {}
    cand = data.get('candidates') or []
    n = len(cand)
    elig = sum(1 for c in cand if isinstance(c, dict) and c.get('eligible'))
    on = data.get('signal_source_on') or (
        isinstance(data.get('settings'), dict) and data['settings'].get('signal_source_on')
    )
    state = 'ligada' if on else 'desligada'
    return (
        f'<p class="muted">TimesFM: {n} candidatos ({elig} elegíveis) · fonte de sinal {state} — '
        f'<a href="/analise-google">Análise Google</a></p>'
    )


def _strategy_phase_select_html(
    strategy_key: str,
    phase: str | None,
    *,
    never_paper_keys: frozenset[str] | set[str],
) -> str:
    key = str(strategy_key or '')
    current = str(phase or 'research')
    if current not in _STRATEGY_PHASE_ALL:
        current = 'research'
    blocks_paper = key in never_paper_keys
    options = []
    for value in _STRATEGY_PHASE_ALL:
        if blocks_paper and value in _STRATEGY_PHASE_PAPER:
            continue
        selected = ' selected' if value == current else ''
        label = _strategy_phase_label(value)
        options.append(f'<option value="{esc(value)}"{selected}>{esc(label)}</option>')
    return (
        f'<select class="strategy-phase-select" data-strategy-key="{esc(key)}" '
        f'data-initial-phase="{esc(current)}" aria-label="Fase de {esc(key)}">'
        f'{"".join(options)}</select>'
    )


def _paper_readiness_html(
    readiness: dict[str, Any] | None,
    *,
    structure_params_unset: bool = False,
    structure_params_missing: list[Any] | None = None,
) -> str:
    data = readiness if isinstance(readiness, dict) else {}
    live = esc(str(data.get('live_trading_enabled') or 'absent'))
    broker_auto = 'sim' if data.get('broker_auto_allowed') else 'não'
    short_note = data.get('account_shorting_note_pt')
    if data.get('account_shorting_enabled') is True:
        shorting = 'sim (auditoria gravada)'
    elif data.get('account_shorting_enabled') is False:
        shorting = 'não (auditoria gravada)'
    else:
        shorting = 'desconhecido'
    switch_rows = ''.join(
        f'<tr><td class="mono">{esc(row.get("key"))}</td><td>{esc(row.get("state"))}</td></tr>'
        for row in (data.get('switches') or [])
        if isinstance(row, dict)
    )
    strat_rows = ''.join(
        f'<tr><td class="mono">{esc(s.get("strategy_key"))}</td>'
        f'<td>{esc(s.get("phase"))}</td>'
        f'<td>{esc(", ".join(s.get("sides") or []))}</td>'
        f'<td>{esc(", ".join(s.get("markets") or []))}</td>'
        f'<td class="muted">{esc(s.get("scan_note") or "—")}</td>'
        f'<td>{esc(s.get("blocker") or "—")}</td></tr>'
        for s in (data.get('strategies') or [])
        if isinstance(s, dict)
    )
    snap = data.get('native_scan_snapshot') if isinstance(data.get('native_scan_snapshot'), dict) else {}
    snap_line = (
        f'Snapshot nativo: {esc(snap.get("status"))} · '
        f'oportunidades={esc(snap.get("opportunity_count"))} · '
        f'as_of={esc(snap.get("as_of_utc") or "—")}'
    )
    note = f'<p class="muted">{esc(short_note)}</p>' if short_note else ''
    structure_note = _n102_structure_params_notice_html(
        structure_params_unset,
        structure_params_missing,
    )
    return (
        '<section class="panel-section"><h2>Prontidão paper (somente leitura)</h2>'
        f'{structure_note}'
        f'<p class="muted">Live: <b>{live}</b> (deve estar off). '
        f'Broker auto (três PAPER_*): <b>{broker_auto}</b>. '
        f'Venda US: <b>{esc(shorting)}</b>.</p>'
        f'{note}'
        f'<p class="warn">{esc(data.get("market_short_limit_pt") or "")}</p>'
        f'<p class="muted">{snap_line}</p>'
        f'<p class="muted">{esc(data.get("worker_criteria_note_pt") or "")}</p>'
        '<h3>Interruptores</h3>'
        '<table><thead><tr><th>Chave</th><th>Estado</th></tr></thead>'
        f'<tbody>{switch_rows}</tbody></table>'
        '<h3>Estratégias (bloqueio atual)</h3>'
        '<table><thead><tr><th>Chave</th><th>Fase</th><th>Lados</th><th>Mercados</th><th>Universo / scan</th><th>Bloqueio</th></tr></thead>'
        f'<tbody>{strat_rows}</tbody></table>'
        '<p class="muted">TimesFM: signal_source_on é fonte do scan TimesFM, não liga as três famílias nativas.</p>'
        '</section>'
    )


def render_strategies_page(bundle: dict[str, Any]) -> str:
    catalog = bundle.get('strategy_catalog') or {}
    strategies = catalog.get('strategies') or []
    raw_np = catalog.get('never_paper_keys') or ()
    never_paper_keys = frozenset(str(k) for k in raw_np)
    if catalog.get('status') == 'LEDGER_UNAVAILABLE' or not strategies:
        rows = (
            '<tr><td colspan="4">Catálogo indisponível (ledger)</td></tr>'
        )
        scripts = ''
    else:
        rows = ''.join(
            f'<tr><td class="mono">{esc(s.get("strategy_key") or "—")}</td>'
            f'<td>{_strategy_phase_select_html(s.get("strategy_key"), s.get("phase"), never_paper_keys=never_paper_keys)}</td>'
            f'<td>{"sim" if s.get("paper_allowed") else "não"}</td>'
            f'<td class="muted">seletor</td></tr>'
            for s in strategies
        )
        scripts = _STRATEGY_PHASE_CONTROL_SCRIPT
    disclaimer = (
        'Altere a fase pelo seletor; a mudança é auditada. '
        'Famílias bloqueadas para paper não mostram fases paper no menu.'
    )
    page_body = (
        f'{_workflow_steps_html("estrategias")}'
        f'{_paper_readiness_html(bundle.get("paper_readiness"), structure_params_unset=bundle.get("structure_params_unset") is True, structure_params_missing=bundle.get("structure_params_missing"))}'
        '<table><thead><tr><th>Chave</th><th>Fase</th><th>Paper permitido</th><th></th></tr></thead>'
        f'<tbody>{rows}</tbody></table><p class="muted">{esc(disclaimer)}</p>'
        '<p class="muted">Sinais de terceiros (pérola) ficam no <a href="/sinais">Feed</a>.</p>'
    )
    return _wrap_panel_page(
        title='Estratégias',
        active='estrategias',
        page_title='Estratégias',
        subtitle='Strategy · catálogo interno; pérola fica no Feed.',
        body=page_body,
        scripts=scripts,
    )


def _order_signal_cell(row: dict[str, Any]) -> str:
    if row.get('signal_id'):
        return f'<code>{esc(row.get("signal_id"))}</code>'
    return esc(row.get('signal_link_notice') or 'sem vínculo com sinal')


def _signals_copy_operating_html(operating: list[dict[str, Any]]) -> str:
    if not operating:
        return (
            f'<div class="empty-state">{esc(_N48_COPY_EMPTY)} '
            f'{esc(_N48_COPY_EMPTY_HINT)}</div>'
        )
    rows = ''.join(
        f'<tr><td class="mono">{esc(o.get("client_order_id") or "—")}</td>'
        f'<td>{esc(o.get("symbol"))}</td><td>{esc(_trade_side_label(o.get("side")))}</td>'
        f'<td>{esc(o.get("origin") or "origem desconhecida")}</td>'
        f'<td>{_order_signal_cell(o)}</td>'
        f'<td>{esc(o.get("broker_status") or o.get("paper_status") or "—")}</td>'
        f'<td class="mono">{esc(o.get("remaining_qty") or o.get("entry_qty") or "—")}</td></tr>'
        for o in operating
    )
    head = (
        '<table><thead><tr><th>ID cliente</th><th>Ativo</th><th>Lado</th>'
        '<th>Origem</th><th>Sinal</th><th>Status</th><th>Qtd rest.</th></tr></thead><tbody>'
    )
    return f'{head}{rows}</tbody></table>'


def _signals_copy_perf_html(perf: dict[str, Any]) -> str:
    label = esc(perf.get('pnl_label') or PERFORMANCE_LABEL_GROSS)
    strategies = perf.get('strategies') or []
    if not strategies:
        return f'<p class="muted">{esc(_N48_COPY_PERF_EMPTY)}</p>'
    rows = ''.join(
        f'<tr><td>{esc(s.get("strategy_key"))}</td>'
        f'<td class="mono">{esc(s.get("gross_usd") or "—")}</td><td>{label}</td></tr>'
        for s in strategies
    )
    return (
        '<h3>Resultado (família de cópia)</h3>'
        f'<p class="warn">Valores rotulados <b>{label}</b> — fila e HTTP 200 não são fill.</p>'
        '<table><thead><tr><th>Família</th><th>Resultado</th><th>Rótulo</th></tr></thead>'
        f'<tbody>{rows}</tbody></table>'
    )


def _signals_copy_research_html(research: list[dict[str, Any]]) -> str:
    if not research:
        return ''
    rows = ''.join(
        f'<tr><td>{esc(c.get("provider"))}</td><td>{esc(c.get("symbol"))}</td>'
        f'<td><code>{esc(c.get("label") or "research_copy_not_order_auth")}</code></td></tr>'
        for c in research
    )
    return (
        f'<h3>Pesquisa (Prodígio)</h3><p class="muted">{esc(_N48_RESEARCH_NOTE)}</p>'
        f'<table><tbody>{rows}</tbody></table>'
    )


def _signals_inventory_html(
    inventory: dict[str, Any],
    *,
    max_items: int = SIGNALS_INVENTORY_SSR_MAX_ITEMS,
) -> str:
    items_all = inventory.get('items') or []
    total = len(items_all)
    items = items_all[:max_items] if total > max_items else items_all
    if not items:
        empty = inventory.get('empty_label') or _N49_INVENTORY_EMPTY
        return (
            f'<h2>{esc(_N49_INVENTORY_SECTION)}</h2>'
            f'<p class="muted">{esc(empty)}</p>'
        )
    label = esc(inventory.get('pnl_label') or PERFORMANCE_LABEL_GROSS)
    rows = ''.join(
        f'<tr><td>{esc(it.get("origin"))}</td>'
        f'<td><code>{esc(it.get("signal_id") or it.get("signal_event_id") or "—")}</code></td>'
        f'<td class="mono">{esc(it.get("operating"))}</td>'
        f'<td class="mono">{esc(it.get("fills_confirmed"))}</td>'
        f'<td class="mono">{esc(it.get("gross_usd_total") or "—")}</td>'
        f'<td>{label}</td></tr>'
        for it in items
    )
    unknown = inventory.get('unknown_unlinked_count') or 0
    extra = ''
    if unknown:
        extra = (
            f'<p class="muted">Vínculo desconhecido em {esc(unknown)} linha(s) — '
            'sem resultado por sinal inventado.</p>'
        )
    note = _ssr_truncate_note(len(items), total)
    return (
        f'<h2>{esc(_N49_INVENTORY_SECTION)}</h2>'
        '<p class="muted">Resultado por sinal só com fill confirmado; valores brutos se o custo faltar.</p>'
        f'{note}'
        '<table><thead><tr><th>Origem</th><th>Sinal</th><th>Em operação</th>'
        f'<th>Fills</th><th>Resultado</th><th>Rótulo</th></tr></thead><tbody>{rows}</tbody></table>'
        f'{extra}'
    )


def _signals_adoption_html(adoption: dict[str, Any]) -> str:
    criteria = adoption.get('criteria_pt') or []
    bullets = ''.join(f'<li>{esc(line)}</li>' for line in criteria)
    phases = adoption.get('catalog_phases') or []
    phase_rows = ''.join(
        f'<tr><td class="mono">{esc(p.get("strategy_key"))}</td>'
        f'<td>{esc(_strategy_phase_label(p.get("phase")))}</td>'
        f'<td>{"sim" if p.get("paper_allowed") else "não"}</td></tr>'
        for p in phases
    )
    phase_table = ''
    if phase_rows:
        phase_table = (
            '<h3>Fases no catálogo</h3>'
            '<table><thead><tr><th>Chave</th><th>Fase</th><th>Paper permitido</th></tr></thead>'
            f'<tbody>{phase_rows}</tbody></table>'
        )
    return (
        f'<h2>{esc(_N49_ADOPTION_SECTION)}</h2>'
        f'<ul>{bullets}</ul>'
        f'{phase_table}'
    )


def _provider_cell(it: dict[str, Any]) -> str:
    return esc(it.get('provider') or it.get('provider_id') or '—')


def _signals_prodigy_pool_html(
    pool: dict[str, Any],
    *,
    max_items: int = SIGNALS_POOL_SSR_MAX_ITEMS,
) -> str:
    items_all = pool.get('items') or []
    total = len(items_all)
    items = items_all[:max_items] if total > max_items else items_all
    if not items:
        return (
            f'<h2>{esc(_N50_POOL_SECTION)}</h2>'
            f'<p class="muted">{esc(_N49_POOL_SUBTITLE)}</p>'
            f'<p class="muted">{esc(_N49_POOL_EMPTY)}</p>'
        )
    rows = ''.join(
        f'<tr><td>{_provider_cell(it)}</td>'
        f'<td>{esc(it.get("status"))}</td>'
        f'<td class="mono">{esc(it.get("prodigy_score"))}</td>'
        f'<td><code>{esc(it.get("label") or "research_tip")}</code></td></tr>'
        for it in items
    )
    disclaimer = esc(pool.get('disclaimer') or 'Research rank only; does not authorize orders.')
    note = _ssr_truncate_note(len(items), total)
    return (
        f'<h2>{esc(_N50_POOL_SECTION)}</h2>'
        f'<p class="muted">{esc(_N49_POOL_SUBTITLE)}</p>'
        f'<p class="muted">{disclaimer}</p>'
        f'{note}'
        f'<table><thead><tr><th>Provedor</th><th>Status</th><th>Score</th>'
        f'<th>Rótulo</th></tr></thead><tbody>{rows}</tbody></table>'
    )


def _signals_operating_section_html(copy: dict[str, Any]) -> str:
    operating = copy.get('operating') or []
    history = copy.get('history') or []
    perf = copy.get('performance') if isinstance(copy.get('performance'), dict) else {}
    research = copy.get('research_copies') or []
    collective2 = copy.get('collective2') if isinstance(copy.get('collective2'), dict) else {}
    subscribed = collective2.get('subscribed') or []
    c2_operating = copy.get('collective2_operating') or []
    label = esc(perf.get('pnl_label') or PERFORMANCE_LABEL_GROSS)
    hist_total = len(history)
    hist_slice = history[:SIGNALS_OPERATING_HISTORY_SSR_MAX]
    hist_rows = ''.join(
        f'<tr><td class="mono">{esc(h.get("client_order_id") or "—")}</td>'
        f'<td>{esc(h.get("symbol"))}</td>'
        f'<td class="mono">{esc(h.get("realized_gross_pnl_usd") or "—")}</td>'
        f'<td>{label}</td></tr>'
        for h in hist_slice
    )
    hist_block = ''
    if hist_rows:
        hist_note = _ssr_truncate_note(len(hist_slice), hist_total)
        hist_block = (
            '<h3>Fills confirmados (família de cópia)</h3>'
            f'{hist_note}'
            '<table><thead><tr><th>ID cliente</th><th>Ativo</th><th>Resultado</th>'
            f'<th>Rótulo</th></tr></thead><tbody>{hist_rows}</tbody></table>'
        )
    subscribed_block = ''
    if subscribed:
        sub_rows = ''.join(
            f'<tr><td class="mono">{esc(s.get("provider_id"))}</td>'
            f'<td>{esc(s.get("status"))}</td>'
            f'<td><code>{esc(s.get("label") or "named_allowlist")}</code></td></tr>'
            for s in subscribed
        )
        subscribed_block = (
            '<h3>Assinados Collective2 (lista nomeada)</h3>'
            '<p class="muted">Identificadores nomeados — não é fill nem promove sozinho.</p>'
            '<table><thead><tr><th>ID provedor</th><th>Status</th><th>Rótulo</th></tr></thead>'
            f'<tbody>{sub_rows}</tbody></table>'
        )
    elif collective2.get('approved_ids'):
        subscribed_block = (
            '<h3>Assinados Collective2 (lista nomeada)</h3>'
            '<p class="muted">Nenhuma ordem paper Collective2 neste recorte; IDs nomeados aguardam operação.</p>'
        )
    c2_ops_block = ''
    if c2_operating:
        c2_ops_block = (
            '<h3>Ordens paper Collective2</h3>'
            f'{_signals_copy_operating_html(c2_operating)}'
        )
    return (
        f'<h2>{esc(_N50_OPERATING_SECTION)}</h2>'
        f'<p class="muted">{esc(_N48_COPY_SUBTITLE)}</p>'
        '<h3>Em operação (paper)</h3>'
        f'{_signals_copy_operating_html(operating)}'
        f'{c2_ops_block}'
        f'{subscribed_block}'
        f'{hist_block}'
        f'{_signals_copy_perf_html(perf)}'
        f'{_signals_copy_research_html(research)}'
    )


def _signals_collective2_section_html(collective2: dict[str, Any]) -> str:
    c2 = collective2 if isinstance(collective2, dict) else {}
    approved = c2.get('approved_ids') or []
    banner = _N50_C2_ALLOWLIST if approved else _N50_C2_EMPTY
    candidates_all = c2.get('candidates') or []
    cand_total = len(candidates_all)
    candidates = (
        candidates_all[:SIGNALS_C2_CANDIDATES_SSR_MAX]
        if cand_total > SIGNALS_C2_CANDIDATES_SSR_MAX
        else candidates_all
    )
    cand_rows = ''.join(
        f'<tr><td class="mono">{esc(c.get("provider_id"))}</td>'
        f'<td>{esc(c.get("name"))}</td>'
        f'<td><code>{esc(c.get("label") or "research_only")}</code></td></tr>'
        for c in candidates
    )
    cand_note = _ssr_truncate_note(len(candidates), cand_total)
    cand_block = (
        f'{cand_note}'
        f'<table><thead><tr><th>ID</th><th>Nome</th><th>Rótulo</th></tr></thead>'
        f'<tbody>{cand_rows}</tbody></table>'
        if cand_rows
        else '<p class="muted">Nenhum candidato de pesquisa gravado no disco.</p>'
    )
    snapshot = c2.get('active_orders_snapshot')
    snap_block = ''
    if isinstance(snapshot, dict):
        snap_block = (
            '<h3>Instantâneo de ordens ativas (somente leitura)</h3>'
            f'<p class="warn">{esc(_N50_C2_SNAPSHOT_LABEL)}</p>'
            f'<p class="muted">Registros: {esc(snapshot.get("active_orders_count", 0))}; '
            f'as_of: {esc(snapshot.get("as_of") or "—")}</p>'
        )
    id_list = ', '.join(str(x) for x in approved) if approved else '—'
    return (
        f'<h2>{esc(_N50_C2_SECTION)}</h2>'
        f'<p class="muted">{esc(_N50_C2_SUBTITLE)}</p>'
        f'<p class="warn">{esc(banner)}</p>'
        f'<p><strong>Lista nomeada:</strong> <span class="mono">{esc(id_list)}</span></p>'
        '<h3>Candidatos de pesquisa (não aprovados automaticamente)</h3>'
        f'{cand_block}'
        f'{snap_block}'
    )


def _format_research_metric(metrics: dict[str, Any] | None, key: str) -> str:
    block = metrics if isinstance(metrics, dict) else {}
    if key not in block:
        return 'indisponível'
    return esc(block[key])


def _preapproval_metrics_block_html(metrics: dict[str, Any] | None) -> str:
    block = metrics if isinstance(metrics, dict) else {}
    spans = []
    for key in _PREAPPROVAL_DISPLAY_METRIC_KEYS:
        label = _PREAPPROVAL_METRIC_LABELS[key]
        value = _format_research_metric(block, key)
        spans.append(
            f'<span class="metric"><strong>{esc(label)}:</strong> {value}</span>'
        )
    return f'<div class="metrics-block">{"".join(spans)}</div>'


def _candidates_refresh_meta_html(refresh: dict[str, Any] | None) -> str:
    block = refresh if isinstance(refresh, dict) else {}
    refreshed_at = str(block.get('refreshed_at') or '').strip()
    sources = block.get('sources_ok')
    if isinstance(sources, list) and sources:
        sources_label = ', '.join(str(s) for s in sources)
    else:
        sources_label = 'nenhuma'
    chunks: list[str] = []
    if refreshed_at:
        chunks.append(f'Última tentativa: <code>{esc(refreshed_at)}</code>')
    chunks.append(f'Fontes OK: <code>{esc(sources_label)}</code>')
    budget = os.environ.get('C2_CLOSED_TRADES_COLLECT_BUDGET_SEC', '').strip()
    if budget:
        chunks.append(f'Orçamento collect C2: <code>{esc(budget)}s</code> (env)')
    if not chunks:
        return ''
    return (
        f'<p class="muted candidates-refresh-meta" role="status">'
        f'{" · ".join(chunks)}</p>'
    )


def _demo_operational_banner_html(status: dict[str, Any] | None) -> str:
    if not isinstance(status, dict):
        return ''
    level = str(status.get('level') or 'blocked')
    text = str(status.get('headline_pt') or '').strip()
    if not text:
        return ''
    if level == 'ok':
        cls = 'inline-alert--ok'
    elif level == 'ok_with_external':
        cls = 'inline-alert--warn'
    else:
        cls = 'inline-alert--err'
    return (
        f'<p class="inline-alert {cls} demo-operational-banner" role="status">'
        f'<strong>Operação demo (meta paper):</strong> {esc(text)}</p>'
    )


def _c2_active_feed_status_html(copy: dict[str, Any]) -> str:
    snap = copy.get('c2_active_orders_snapshot') if isinstance(copy, dict) else None
    if not isinstance(snap, dict):
        return ''
    as_of = str(snap.get('as_of') or '—')
    active = snap.get('active_count')
    new_ch = snap.get('new_or_changed_count')
    note = str(snap.get('note') or '').strip()
    ids = snap.get('strategy_ids')
    id_bit = ''
    if isinstance(ids, list) and ids:
        id_bit = f' · ids: {", ".join(str(x) for x in ids[:5])}'
    note_bit = f' · {note}' if note else ''
    return (
        f'<p class="muted c2-active-feed-status" role="status">'
        f'Instantâneo ordens ativas C2 (c2-active-feed): '
        f'<strong>{esc(as_of)}</strong> · ativas <strong>{esc(active)}</strong> · '
        f'novas desde último poll <strong>{esc(new_ch)}</strong>'
        f'{esc(id_bit)}{esc(note_bit)}. Somente leitura; ≠ fill.</p>'
    )


def _demo_loop_status_html(copy: dict[str, Any]) -> str:
    raw = copy.get('demo_loop_status') if isinstance(copy, dict) else None
    if not isinstance(raw, dict):
        return ''
    recorded = str(raw.get('recorded_at_utc') or '—')
    status = str(raw.get('status') or '—')
    enqueued = raw.get('enqueued')
    reject = str(raw.get('reject_code') or raw.get('note') or '').strip()
    approved = raw.get('approved_ids')
    detail = f'enfileirados: {enqueued}' if enqueued is not None else ''
    if isinstance(approved, list) and approved:
        detail = f'{detail} · ids adotados: {", ".join(str(x) for x in approved[:5])}'.strip(' ·')
    if reject:
        detail = f'{detail} · {reject}'.strip(' ·')
    return (
        f'<p class="muted demo-loop-status" role="status">'
        f'Último ciclo laço demo C2 (N65): <strong>{esc(status)}</strong> · '
        f'{esc(recorded)}'
        f'{(" · " + esc(detail)) if detail else ""}'
        f'. Live desligado; ingest ≠ fill.</p>'
    )


def _candidates_refresh_warning_html(copy: dict[str, Any]) -> str:
    block = copy if isinstance(copy, dict) else {}
    refresh = block.get('candidates_refresh')
    issues: list[str] = []
    status: str | None = None
    refresh_record: dict[str, Any] | None = None
    if isinstance(refresh, dict):
        refresh_record = refresh
        raw_issues = refresh.get('issues')
        if isinstance(raw_issues, list):
            issues = [str(item) for item in raw_issues if str(item).strip()]
        status_val = refresh.get('status')
        status = str(status_val) if status_val is not None else None
    if not issues:
        pre = block.get('preapproval') or {}
        if isinstance(pre, dict):
            raw_issues = pre.get('refresh_issues')
            if isinstance(raw_issues, list):
                issues = [str(item) for item in raw_issues if str(item).strip()]
            status_val = pre.get('refresh_status')
            status = str(status_val) if status_val is not None else status
    meta = _candidates_refresh_meta_html(refresh_record)
    if not issues:
        return meta
    if status and status not in ('partial', 'ok'):
        return meta
    items = ''.join(f'<li><code>{esc(issue)}</code></li>' for issue in issues)
    banner = (
        '<div class="inline-alert inline-alert--warn partial-refresh-banner" '
        'role="status" aria-live="polite">'
        '<p><strong>Atualização parcial.</strong> Algumas fontes falharam; '
        'a fila abaixo mantém as plataformas que responderam.</p>'
        f'<ul class="partial-issues-list">{items}</ul></div>'
    )
    return f'{meta}{banner}'


def _ssr_truncate_note(shown: int, total: int, *, api_hint: bool = False) -> str:
    if total <= shown:
        return ''
    extra = ' Lista completa: <code>GET /api/signals</code>.' if api_hint else ''
    return (
        f'<p class="muted ssr-truncate-note" role="status">'
        f'Mostrando {shown} de {total} nesta página.{extra}</p>'
    )


def _signals_collapsible_section(summary: str, inner_html: str) -> str:
    return (
        f'<details class="signals-secondary">'
        f'<summary>{esc(summary)}</summary>'
        f'<div class="signals-secondary__body">{inner_html}</div>'
        f'</details>'
    )


def _signals_more_details_group(sections: list[tuple[str, str]]) -> str:
    inner = ''.join(
        _signals_collapsible_section(summary, body) for summary, body in sections
    )
    return (
        f'<details class="signals-secondary signals-more" id="sinais-more-details">'
        f'<summary>{esc(_N70_MORE_DETAILS_SUMMARY)}</summary>'
        f'<div class="signals-more__body">{inner}</div>'
        f'</details>'
    )


def _preapproval_action_buttons(
    plat_raw: str,
    pid_raw: str,
    *,
    allow_adopt: bool,
) -> str:
    plat_attr = html.escape(plat_raw, quote=True)
    pid_attr = html.escape(pid_raw, quote=True)
    reject = (
        f'<button type="button" class="btn btn-danger-outline" data-provider-action="reject" '
        f'data-platform="{plat_attr}" data-provider-id="{pid_attr}">Rejeitar</button>'
    )
    if not allow_adopt:
        return reject
    approve = (
        f'<button type="button" class="btn btn-primary" data-provider-action="approve" '
        f'data-platform="{plat_attr}" data-provider-id="{pid_attr}">'
        f'{esc(_N64_ADOPT_DEMO_BUTTON)}</button>'
    )
    return f'{approve} {reject}'


def _preapproval_data_table(
    items: list[dict[str, Any]],
    *,
    empty_label: str,
    allow_adopt: bool,
) -> str:
    if not items:
        return f'<div class="empty-state">{esc(empty_label)}</div>'
    rows = []
    for item in items:
        metrics = item.get('metrics') if isinstance(item.get('metrics'), dict) else {}
        metrics_block = _preapproval_metrics_block_html(metrics)
        plat_raw = str(item.get('platform') or '—')
        pid_raw = str(item.get('provider_id') or '—')
        plat = esc(plat_raw)
        pid = esc(pid_raw)
        adopted_demo = bool(item.get('adopted_for_execution_demo'))
        status_badge = _preapproval_status_badge(
            item.get('status'), adopted_for_demo=adopted_demo
        )
        note = str(item.get('young_history_note') or '').strip()
        note_cell = esc(note) if note else '—'
        rows.append(
            f'<tr><td>{plat}</td><td class="mono">{pid}</td>'
            f'<td>{metrics_block}</td><td>{note_cell}</td><td>{status_badge}</td>'
            f'<td>{_preapproval_action_buttons(plat_raw, pid_raw, allow_adopt=allow_adopt)}</td></tr>'
        )
    return (
        '<table class="inbox-table"><thead><tr>'
        '<th>Plataforma</th><th>Identificador</th>'
        '<th>Métricas (pesquisa)</th><th>Observação</th><th>Status</th><th>Ações</th>'
        f'</tr></thead><tbody>{"".join(rows)}</tbody></table>'
    )


def _preapproval_status_badge(status: Any, *, adopted_for_demo: bool = False) -> str:
    if adopted_for_demo:
        css = 'badge-status badge-status--approved'
        return f'<span class="{css}">{esc(_N64_ADOPTED_DEMO_BADGE)}</span>'
    raw = str(status or 'pending').lower()
    if raw == 'approved':
        css = 'badge-status badge-status--approved'
    elif raw == 'rejected':
        css = 'badge-status badge-status--rejected'
    else:
        css = 'badge-status badge-status--pending'
    return f'<span class="{css}">{esc(status or "pending")}</span>'


def _signals_preapproval_section_html(
    preapproval: dict[str, Any],
    *,
    copy: dict[str, Any] | None = None,
    timesfm_block: dict[str, Any] | None = None,
) -> str:
    block = preapproval if isinstance(preapproval, dict) else {}
    discovery = block.get('discovery') if isinstance(block.get('discovery'), dict) else {}
    pearl_cap_banner = ''
    total = discovery.get('pearl_eligible_total')
    raw_n = discovery.get('collective2_raw_ids_on_disk')
    n_cand = len(block.get('candidate_queue') or [])
    n_adopt = len(block.get('adopted_queue') or [])
    if total is not None:
        pearl_cap_banner = (
            f'<p class="muted pearl-cap-note" role="status">'
            f'Candidatos: {n_cand} · Adotados: {n_adopt} · '
            f'{total} elegíveis (research 15d, todas as plataformas na tabela). '
            f'Arquivos brutos C2 no disco: {raw_n} — entrar na lista exige rank/search, '
            f'não só arquivo bruto. Se Collective2 falhar no refresh, a lista pode ficar curta.</p>'
        )
    partial_banner = _candidates_refresh_warning_html(copy or {})
    demo_loop_banner = _demo_loop_status_html(copy or {})
    c2_active_banner = _c2_active_feed_status_html(copy or {})
    demo_off = str(block.get('demo_operation_off_notice') or '').strip()
    demo_off_html = ''
    if demo_off:
        demo_off_html = (
            f'<p class="inline-alert inline-alert--warn" role="status">{esc(demo_off)}</p>'
        )
    candidates = list(block.get('candidate_queue') or [])
    adopted = list(block.get('adopted_queue') or [])
    if not candidates and not adopted:
        eligible = block.get('eligible_queue') or block.get('queue') or []
        candidates = [r for r in eligible if not r.get('adopted_for_execution_demo')]
        adopted = [r for r in eligible if r.get('adopted_for_execution_demo')]
    candidates_table = _preapproval_data_table(
        candidates,
        empty_label=_N51_PREAPPROVAL_EMPTY,
        allow_adopt=True,
    )
    adopted_table = _preapproval_data_table(
        adopted,
        empty_label=_INBOX_ADOPTED_EMPTY,
        allow_adopt=False,
    )
    refresh_controls = (
        '<div class="section-header">'
        f'<p class="muted" style="margin:0">{esc(_N51_PREAPPROVAL_SUBTITLE)}</p>'
        '<button type="button" class="btn btn-outline" id="reload-candidates">'
        '<span aria-hidden="true">↻</span> Atualizar candidatos</button>'
        '</div>'
        f'<p class="muted panel-hint">{esc(_CANDIDATES_RELOAD_HINT)}</p>'
        '<div id="reload-feedback" class="inline-alert" aria-live="polite" role="status" hidden></div>'
    )
    timesfm_line = _timesfm_sinais_muted_line(timesfm_block)
    inner = (
        f'<h2 id="sinais-heading">{esc(_N51_PREAPPROVAL_SECTION)}</h2>'
        f'{timesfm_line}'
        f'<p class="pearl-criteria" role="note">{esc(_N63_PEARL_CRITERIA)}</p>'
        f'{pearl_cap_banner}'
        f'{partial_banner}'
        f'{c2_active_banner}'
        f'{demo_loop_banner}'
        f'{demo_off_html}'
        f'{refresh_controls}'
        f'<h3 class="inbox-section-title">{esc(_INBOX_CANDIDATES_HEADING)}</h3>'
        f'{candidates_table}'
        f'<h3 class="inbox-section-title">{esc(_INBOX_ADOPTED_HEADING)}</h3>'
        f'{adopted_table}'
    )
    return (
        f'<section class="pearl-hero sinais-hero" aria-labelledby="sinais-heading">'
        f'{inner}'
        f'</section>'
    )


def _signals_audit_section_html(
    signals: list[dict[str, Any]],
    *,
    max_rows: int = SIGNALS_AUDIT_SSR_MAX_ROWS,
) -> str:
    total = len(signals)
    page = signals[:max_rows] if total > max_rows else signals
    rows = ''.join(
        f'<tr><td class="mono">{esc(s.get("received_at") or "—")}</td>'
        f'<td>{esc(s.get("origin"))}</td><td>{esc(s.get("symbol"))}</td>'
        f'<td>{esc(s.get("market"))}</td><td>{esc(s.get("destination"))}</td>'
        f'<td>{esc(s.get("reject_reason") or "—")}</td></tr>'
        for s in page
    ) or f'<tr><td colspan="6">{esc(_N48_AUDIT_EMPTY)}</td></tr>'
    note = _ssr_truncate_note(len(page), total, api_hint=True)
    return (
        f'<h2>{esc(_N48_AUDIT_SECTION)}</h2>'
        f'<p class="muted">{esc(_N48_AUDIT_SUBTITLE)}</p>'
        f'{note}'
        '<table><thead><tr><th>Hora</th><th>Origem</th><th>Ativo</th><th>Mercado</th>'
        f'<th>Destino</th><th>Motivo</th></tr></thead><tbody>{rows}</tbody></table>'
    )


def render_signals_page(
    bundle: dict[str, Any],
    triggers: dict[str, Any] | None = None,
) -> str:
    import os

    copy = bundle.get('copy') if isinstance(bundle.get('copy'), dict) else {}
    signals = bundle.get('signals') or []
    from panel_build_info import resolve_app_git_sha

    app_version = resolve_app_git_sha()
    version_line = (
        f'<p class="muted panel-version">Versão do painel: '
        f'<code>{esc(app_version)}</code></p>'
    )
    epic = bundle.get('platform_epic') if isinstance(bundle.get('platform_epic'), dict) else {}
    epic_line = ''
    if epic.get('status') == 'closed':
        epic_line = (
            f'<p class="muted epic-closeout" role="status">'
            f'{esc(str(epic.get("note_pt") or ""))}</p>'
        )
    operating_body = _signals_operating_section_html(copy)
    preapproval_body = _signals_preapproval_section_html(
        copy.get('preapproval') or {},
        copy=copy,
        timesfm_block=bundle.get('timesfm') if isinstance(bundle.get('timesfm'), dict) else None,
    )
    inventory_body = _signals_inventory_html(copy.get('inventory') or {})
    c2_body = _signals_collective2_section_html(copy.get('collective2') or {})
    pool_body = _signals_prodigy_pool_html(copy.get('prodigy_pool') or {})
    adoption_body = _signals_adoption_html(copy.get('adoption') or {})
    audit_body = _signals_audit_section_html(signals)
    deferred_body = _deferred_signals_section_html(bundle.get('deferred_signals'))
    timesfm_block = bundle.get('timesfm') if isinstance(bundle.get('timesfm'), dict) else {}
    order_annotations_body = _timesfm_annotations_section(timesfm_block)
    footer = f'<p class="muted">{esc(_N48_FOOTER)}</p>'
    more = _signals_more_details_group([
        ('Em operação (cópia paper)', operating_body),
        ('Inventário de sinais', inventory_body),
        ('Collective2 — política de cópia', c2_body),
        ('Pool Prodígio (pesquisa)', pool_body),
        ('Critérios de adoção (referência)', adoption_body),
        ('Auditoria de ingresso', audit_body),
    ])
    strips_html, strip_scripts = _operator_strips_html(triggers)
    op_banner = _demo_operational_banner_html(bundle.get('demo_operational_status'))
    body = (
        f'{_workflow_steps_html("sinais")}'
        f'{strips_html}'
        f'{version_line}'
        f'{epic_line}'
        f'{op_banner}'
        f'{preapproval_body}'
        f'{order_annotations_body}'
        f'{deferred_body}'
        f'{more}'
        f'{footer}'
    )
    research = (
        '<aside class="research-banner">'
        'Feed — coleta e pérola. Aprovar não é fill. Live desligado.</aside>'
    )
    scripts = strip_scripts + _PROVIDER_APPROVAL_SCRIPT + _CANDIDATES_RELOAD_SCRIPT
    return _wrap_panel_page(
        title='Sinais',
        active='sinais',
        page_title='Sinais',
        subtitle='Candidatos e adotados — uma coluna por plataforma. Pesquisa — não é fill.',
        research_banner=research,
        body=body,
        scripts=scripts,
    )


def render_prodigy_page(bundle: dict[str, Any], opportunities: dict[str, Any]) -> str:
    items = (opportunities or {}).get('items') or []
    disclaimer = esc((opportunities or {}).get('disclaimer') or 'Sugestão de pesquisa — não autoriza ordem.')
    rank_rows = ''.join(
        f'<tr><td>{_provider_cell(o)}</td><td>{esc(o.get("status"))}</td>'
        f'<td class="mono">{esc(o.get("prodigy_score"))}</td>'
        f'<td><code>{esc(o.get("label", "research_tip"))}</code></td></tr>'
        for o in items
    ) or '<tr><td colspan="4">Execute prodigy-rank (research)</td></tr>'
    copied = bundle.get('prodigy', {}).get('copied_signals') or []
    copy_rows = ''.join(
        f'<tr><td>{esc(c.get("provider"))}</td><td>{esc(c.get("symbol"))}</td>'
        f'<td>{esc(c.get("signal_id"))}</td></tr>'
        for c in copied
    ) or '<tr><td colspan="3">Nenhuma cópia registrada</td></tr>'
    body = (
        f'<p class="warn">Ranking e cópias são pesquisa — não autorizam ordem.</p>'
        f'<p class="muted">{disclaimer}</p>'
        f'<h2>Ranking (rótulo <code>research_tip</code>)</h2><table><tbody>{rank_rows}</tbody></table>'
        f'<h2>Sinais copiados</h2><table><tbody>{copy_rows}</tbody></table>'
    )
    return _wrap_panel_page(
        title='Prodígio',
        active='prodigy',
        page_title='Prodígio',
        subtitle='Ranking e cópias — somente pesquisa.',
        research_banner=(
            '<aside class="research-banner">Prodígio — pesquisa; não autoriza ordem.</aside>'
        ),
        body=body,
    )


def _performance_metric_value(strategy_row: dict[str, Any]) -> str:
    raw = strategy_row.get('gross_usd')
    if raw is not None:
        return str(raw)
    cents = strategy_row.get('gross_brl_cents')
    if cents is not None:
        return str(cents)
    return '—'


def _performance_bars_html(strategies: list[dict[str, Any]]) -> str:
    parsed: list[tuple[str, float, str]] = []
    for row in strategies:
        key = str(row.get('strategy_key') or '—')
        display = _performance_metric_value(row)
        try:
            magnitude = abs(float(str(display).replace(',', '.')))
        except (TypeError, ValueError):
            continue
        parsed.append((key, magnitude, display))
    if not parsed:
        return '<p class="muted">Sem breakdown — nenhum fill confirmado.</p>'
    max_val = max(m for _, m, _ in parsed) or 1.0
    bars = []
    for key, magnitude, display in sorted(parsed, key=lambda x: x[1], reverse=True):
        width = max(2, min(100, int(100 * magnitude / max_val)))
        bars.append(
            f'<div class="perf-bar"><span class="perf-bar__name">{esc(key)}</span>'
            f'<div class="perf-bar__track"><span class="perf-bar__fill" '
            f'style="width:{width}%"></span></div>'
            f'<span class="perf-bar__val mono">{esc(display)}</span></div>'
        )
    return f'<div class="perf-bars" aria-label="Breakdown por estratégia">{"".join(bars)}</div>'


def render_performance_page(perf: dict[str, Any]) -> str:
    label = esc(perf.get('pnl_label') or PERFORMANCE_LABEL_GROSS)
    total = perf.get('total_gross_usd') or perf.get('total_gross_brl_cents') or 'Indisponível'
    source = esc(str(perf.get('source') or 'confirmed_fills_only'))
    counted = esc(str(perf.get('orders_included', 0)))
    strategies = perf.get('strategies') or []
    strat_rows = ''.join(
        f'<tr><td>{esc(s.get("strategy_key"))}</td>'
        f'<td class="mono">{esc(_performance_metric_value(s))}</td>'
        f'<td>{label}</td></tr>'
        for s in strategies
    ) or '<tr><td colspan="3">Sem fills confirmados</td></tr>'
    bars = _performance_bars_html(strategies)
    body = (
        f'{_workflow_steps_html("performance")}'
        f'<p class="warn">Valores rotulados <b>{label}</b> — ordens sem fill não entram.</p>'
        '<div class="perf-kpi-grid">'
        f'<div class="perf-kpi"><span class="perf-kpi__label">Equity ({label})</span>'
        f'<div class="perf-kpi__value mono">{esc(total)}</div></div>'
        f'<div class="perf-kpi"><span class="perf-kpi__label">Fills incluídos</span>'
        f'<div class="perf-kpi__value">{counted}</div></div>'
        f'<div class="perf-kpi"><span class="perf-kpi__label">Fonte</span>'
        f'<div class="perf-kpi__value" style="font-size:var(--text-sm)">{source}</div></div>'
        '</div>'
        '<h2>Breakdown</h2>'
        f'{bars}'
        '<h2>Tabela</h2>'
        '<table><thead><tr><th>Estratégia</th><th>Resultado</th><th>Rótulo</th></tr></thead>'
        f'<tbody>{strat_rows}</tbody></table>'
        '<p class="muted"><a href="/historico">Journal</a> · detalhe ordem a ordem.</p>'
    )
    return _wrap_panel_page(
        title='Performance',
        active='performance',
        page_title='Performance',
        subtitle='Equity / breakdown — só fills confirmados. Live desligado.',
        body=body,
    )
