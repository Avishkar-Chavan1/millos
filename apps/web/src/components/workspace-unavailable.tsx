export function WorkspaceUnavailable() {
  return <main className="auth-main"><div className="auth-card" role="alert"><h1>Workspace temporarily unavailable</h1><p>Your workspace could not be verified. No new workspace has been created. Retry when the API is available.</p><a className="button button-green" href="/api/auth/restore">Retry workspace</a></div></main>;
}
