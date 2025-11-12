// Model admin UI removed. Admin-related functionality (model upload, server-side preset management)
// has been disabled/removed from the frontend by project policy. Server endpoints for model
// upload and preset management remain available but are now public (no admin requirement).

import React from 'react';

export default function ModelAdmin() {
  return (
    <section style={{padding:20}}>
      <h2>Model Administration</h2>
      <p className="muted">This UI has been removed. Management of models and presets is handled via the backend API.</p>
    </section>
  );
}
