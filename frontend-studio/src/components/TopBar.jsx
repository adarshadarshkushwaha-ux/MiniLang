import Icon from './Icons'

export default function TopBar({ theme, onToggleTheme, onToggleExplorer, explorerOpen }) {
  return (
    <header className="studio-nav">
      <div className="wordmark"><span className="brand-mark" aria-hidden="true"><i /><i /><i /></span>MiniLang</div>
      <span className="nav-divider" />
      <button className="nav-link" onClick={onToggleExplorer} aria-expanded={explorerOpen} aria-controls="explorer">
        <Icon name="explorer" /> Explorer
      </button>
      <a className="docs-link" aria-label="Open MiniLang API documentation" title="API documentation" href={`${window.location.protocol}//${window.location.hostname}:8000/docs`} target="_blank" rel="noreferrer"><Icon name="book" /><span>API docs</span></a>
      <button className="theme-button" onClick={onToggleTheme} aria-label={`Switch to ${theme === 'dark' ? 'light' : 'dark'} theme`}>
        <Icon name={theme === 'dark' ? 'sun' : 'moon'} size={18} />
      </button>
    </header>
  )
}
