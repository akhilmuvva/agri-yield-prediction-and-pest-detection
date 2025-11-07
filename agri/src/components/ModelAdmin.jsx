import React, { useEffect, useState } from 'react';

export default function ModelAdmin(){
  const [info, setInfo] = useState(null);
  const [loading, setLoading] = useState(false);
  const [uploading, setUploading] = useState(false);
  const [message, setMessage] = useState(null);
  const [preset, setPreset] = useState(() => localStorage.getItem('agri:categoryPreset') || 'relative');
  const [customText, setCustomText] = useState(() => localStorage.getItem('agri:categoryConfig') || '');

  const base = import.meta.env.VITE_API_BASE || '';

  useEffect(()=>{
    fetchInfo();
    fetchPresets();
  }, []);

  const [serverPresets, setServerPresets] = useState(null);
  const [serverMessage, setServerMessage] = useState(null);

  const defaultPresets = {
    relative: {
      mode: 'ratio',
      buckets: [
        { threshold: 0.75, label: 'Very Poor', color: '#c9302c' },
        { threshold: 0.9, label: 'Poor', color: '#d9534f' },
        { threshold: 1.0, label: 'Below average', color: '#f0ad4e' },
        { threshold: 1.1, label: 'Average', color: '#5bc0de' },
        { threshold: 1.25, label: 'Above average', color: '#5cb85c' },
        { threshold: Infinity, label: 'Excellent', color: '#4a8a0f' }
      ]
    },
    absolute: {
      mode: 'absolute',
      buckets: [
        { threshold: 2.0, label: 'Very Low', color: '#c9302c' },
        { threshold: 3.5, label: 'Low', color: '#f0ad4e' },
        { threshold: 5.0, label: 'Average', color: '#5bc0de' },
        { threshold: 7.0, label: 'High', color: '#5cb85c' },
        { threshold: Infinity, label: 'Outstanding', color: '#4a8a0f' }
      ]
    },
    crop: {
      mode: 'crop',
      map: {
        Wheat: [0.75,0.9,1.0,1.1,1.25],
        Rice: [0.75,0.9,1.0,1.1,1.25],
        Maize: [0.75,0.9,1.0,1.1,1.25],
        Cotton: [0.75,0.9,1.0,1.1,1.25],
        Sugarcane: [0.75,0.9,1.0,1.1,1.25]
      },
      labels: ['Very Poor','Poor','Below average','Average','Above average','Excellent'],
      colors: ['#c9302c','#d9534f','#f0ad4e','#5bc0de','#5cb85c','#4a8a0f']
    }
  };

  async function fetchPresets(){
    if(!base) return;
    try{
      const res = await fetch(`${base}/api/yield/presets/`);
      if(!res.ok) return;
      const j = await res.json();
      setServerPresets(j.presets || []);
    }catch(e){
      // ignore
    }
  }

  async function savePresetToServer(name, config, is_default=false){
    if(!base) { setServerMessage({type:'error', text:'No backend configured'}); return; }
    try{
      const res = await fetch(`${base}/api/yield/presets/`, { method: 'POST', headers: {'Content-Type':'application/json'}, credentials: 'include', body: JSON.stringify({name, config, is_default}) });
      const j = await res.json();
      if(!res.ok){ setServerMessage({type:'error', text: j.error || JSON.stringify(j)}); }
      else { setServerMessage({type:'ok', text: 'Preset saved on server.'}); fetchPresets(); }
    }catch(e){ setServerMessage({type:'error', text: e.message}); }
  }

  async function fetchInfo(){
    if(!base) return;
    setLoading(true);
    try{
      const res = await fetch(`${base}/api/yield/model_info/`);
      const j = await res.json();
      setInfo(j);
    }catch(e){
      setMessage({type:'error', text: 'Failed to fetch model info'});
    }finally{ setLoading(false); }
  }

  async function handleUpload(e){
    const file = e.target.files && e.target.files[0];
    if(!file) return;
    if(!base){ setMessage({type:'error', text:'No backend configured (VITE_API_BASE)'}); return; }
    const fd = new FormData();
    fd.append('model', file);
    // if feature names are present in info, include them
    if(info && info.feature_names) fd.append('feature_names', JSON.stringify(info.feature_names));
    try{
      setUploading(true); setMessage(null);
      const res = await fetch(`${base}/api/yield/upload_model/`, { method: 'POST', body: fd, credentials: 'include' });
      const j = await res.json();
      if(!res.ok){ setMessage({type:'error', text: j.model_error || j.error || JSON.stringify(j)}); }
      else { setMessage({type:'ok', text:'Model uploaded successfully'}); fetchInfo(); }
    }catch(err){ setMessage({type:'error', text: err.message}); }
    finally{ setUploading(false); }
  }

  function applyPreset(p){
    setPreset(p);
    localStorage.setItem('agri:categoryPreset', p);
    // if switching away from custom, clear stored custom config
    if(p !== 'custom'){
      localStorage.removeItem('agri:categoryConfig');
    }
    setMessage({type:'ok', text: `Preset '${p}' saved to localStorage for this browser.`});
  }

  function saveCustom(){
    try{
      JSON.parse(customText || '{}');
      localStorage.setItem('agri:categoryConfig', customText || '');
      localStorage.setItem('agri:categoryPreset','custom');
      setPreset('custom');
      setMessage({type:'ok', text: 'Custom config saved.'});
    }catch(e){ setMessage({type:'error', text: 'Invalid JSON: ' + e.message}); }
  }

  return (
    <section className="model-admin container" style={{padding:'20px 0'}}>
      <h2>Model Admin</h2>
      <p className="muted">Upload Keras models (.h5 or .keras) and view model metadata. This page stores category presets in your browser's localStorage.</p>

      <div className="card" style={{padding:12,marginBottom:12}}>
        <h4>Model status</h4>
        {loading && <div>Loading...</div>}
        {!loading && info && (
          <div>
            <div><strong>Model loaded:</strong> {String(info.model_loaded)}</div>
            <div><strong>Expected features:</strong> {String(info.expected_features)}</div>
            <div><strong>Feature names:</strong> {info.feature_names ? info.feature_names.join(', ') : '—'}</div>
          </div>
        )}
        {!loading && !info && <div className="muted">No model info available.</div>}
      </div>

      <div className="card" style={{padding:12,marginBottom:12}}>
        <h4>Upload model</h4>
        <input type="file" accept=".h5,.keras" onChange={handleUpload} />
        <div style={{marginTop:8}}>
          <button className="btn" onClick={fetchInfo} disabled={loading}>Refresh</button>
          {uploading && <span style={{marginLeft:8}}>Uploading...</span>}
        </div>
      </div>

      <div className="card" style={{padding:12,marginBottom:12}}>
        <h4>Category presets</h4>
        <p className="muted">Choose how prediction categories appear in the UI. Preset is saved to your browser.</p>
        <div style={{display:'flex',gap:8,alignItems:'center',marginBottom:8}}>
          <select value={preset} onChange={(e)=>applyPreset(e.target.value)} className="input select">
            <option value="relative">Relative (ratio vs crop base)</option>
            <option value="absolute">Absolute (t/ha bands)</option>
            <option value="crop">Crop-specific bands</option>
            <option value="custom">Custom (JSON)</option>
          </select>
          <button className="btn" onClick={()=>{ localStorage.removeItem('agri:categoryPreset'); localStorage.removeItem('agri:categoryConfig'); setPreset('relative'); setMessage({type:'ok',text:'Presets reset.'}); }}>Reset</button>
          <button className="btn" onClick={()=>{
            // save currently selected preset to server
            let cfg = null;
            if(preset === 'custom'){
              try { cfg = JSON.parse(customText || '{}'); }
              catch(e){ setServerMessage({type:'error', text:'Invalid custom JSON'}); return; }
            } else {
              cfg = defaultPresets[preset];
            }
            const name = `preset_${preset}_${Date.now()}`;
            savePresetToServer(name, cfg, true);
          }}>Save to server</button>
        </div>
        {preset === 'custom' && (
          <div>
            <textarea value={customText} onChange={(e)=>setCustomText(e.target.value)} style={{width:'100%',minHeight:120}} />
            <div style={{marginTop:8}}>
              <button className="btn" onClick={saveCustom}>Save custom config</button>
            </div>
          </div>
        )}
      </div>

      {message && (
        <div style={{marginTop:8,color: message.type === 'error' ? '#a00000' : '#107010'}}>{message.text}</div>
      )}
      {serverMessage && (
        <div style={{marginTop:8,color: serverMessage.type === 'error' ? '#a00000' : '#107010'}}>{serverMessage.text}</div>
      )}
      {serverPresets && (
        <div className="card" style={{padding:12,marginTop:12}}>
          <h4>Server presets</h4>
          <ul>
            {serverPresets.map(p => (
              <li key={p.id}><strong>{p.name}</strong> {p.is_default ? '(default)' : ''} <pre style={{display:'inline',marginLeft:8}}>{JSON.stringify(p.config)}</pre></li>
            ))}
          </ul>
        </div>
      )}
    </section>
  );
}
