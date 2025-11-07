import React, { useState, useEffect } from "react";
import "../styles/yield.css";

function Select({ label, value, onChange, options, placeholder }) {
  return (
    <label className="field">
      <div className="field-label">{label}</div>
      <select value={value} onChange={onChange} className="input select">
        <option value="">{placeholder || "Select..."}</option>
        {options.map((o) => (
          <option key={o} value={o}>{o}</option>
        ))}
      </select>
    </label>
  );
}

function TextField({ label, value, onChange, placeholder, type = "text" }) {
  return (
    <label className="field">
      <div className="field-label">{label}</div>
      <input className="input" value={value} onChange={onChange} placeholder={placeholder} type={type} />
    </label>
  );
}

export default function YieldPrediction() {
  const [state, setState] = useState("");
  const [crop, setCrop] = useState("");
  const [soil, setSoil] = useState("");
  const [fert, setFert] = useState("");
  const [pestType, setPestType] = useState("");
  const [pestQty, setPestQty] = useState("");
  const [rainfall, setRainfall] = useState("");
  const [sowingDate, setSowingDate] = useState("");
  const [harvestDate, setHarvestDate] = useState("");
  const [result, setResult] = useState(null);
  const [backendAvailable, setBackendAvailable] = useState(false);
  const [advanced, setAdvanced] = useState(false);
  const [extraFeaturesText, setExtraFeaturesText] = useState('');
  const [uploadStatus, setUploadStatus] = useState(null);
  const [expectedFeaturesTotal, setExpectedFeaturesTotal] = useState(null);
  const [extraFields, setExtraFields] = useState([]);
  const [featureNames, setFeatureNames] = useState(null);
  const [extraFieldErrors, setExtraFieldErrors] = useState([]);
  const [categoryPreset, setCategoryPreset] = useState('relative');
  const [categoryConfig, setCategoryConfig] = useState(null);
  const [customConfigText, setCustomConfigText] = useState('');
  const [customConfigError, setCustomConfigError] = useState(null);

  const EXTRA_MIN = -1000000;
  const EXTRA_MAX = 1000000;

  function validateExtraField(val) {
    if (val === null || val === undefined) return null;
    const s = String(val).trim();
    if (s === '') return null; // empty allowed
    const n = Number(s);
    if (!Number.isFinite(n)) return 'Must be a number';
    if (n < EXTRA_MIN) return `Must be ≥ ${EXTRA_MIN}`;
    if (n > EXTRA_MAX) return `Must be ≤ ${EXTRA_MAX}`;
    return null;
  }
  useEffect(()=>{
    // fetch model info on mount so we can render structured extra fields
    const base = import.meta.env.VITE_API_BASE || '';
    if (!base) return;
    (async ()=>{
      try {
        const res = await fetch(`${base}/api/yield/model_info/`);
        if (!res.ok) return;
        const j = await res.json();
        if (typeof j.expected_features === 'number') {
          setExpectedFeaturesTotal(j.expected_features);
          const needed = Math.max(0, j.expected_features - 2);
          setExtraFields(Array.from({length: needed}).map(()=>''));
          setExtraFieldErrors(Array.from({length: needed}).map(()=>null));
        }
        if (j.feature_names && Array.isArray(j.feature_names)) {
          setFeatureNames(j.feature_names);
          // if feature names define count, ensure expectedFeaturesTotal aligns
          if (!j.expected_features) {
            const total = j.feature_names.length;
            setExpectedFeaturesTotal(total);
            const needed = Math.max(0, total - 2);
            setExtraFields(Array.from({length: needed}).map(()=>''));
          }
          // if server exposes an active preset and user hasn't overridden locally, apply it
          try{
            const serverPreset = j.active_preset;
            const savedPreset = localStorage.getItem('agri:categoryPreset');
            const savedConfig = localStorage.getItem('agri:categoryConfig');
            if (serverPreset && !savedPreset && !savedConfig) {
              if (serverPreset.config) {
                setCategoryConfig(serverPreset.config);
                setCategoryPreset(serverPreset.name || 'server');
              }
            }
          }catch(e){/*ignore*/}
        }
      } catch (e) {
        // ignore
      }
    })();
      // initialize category config presets
      // load saved preset from localStorage if present
      const savedPreset = localStorage.getItem('agri:categoryPreset');
      const savedConfig = localStorage.getItem('agri:categoryConfig');

      const relative = {
        mode: 'ratio',
        buckets: [
          { threshold: 0.75, label: 'Very Poor', color: '#c9302c' },
          { threshold: 0.9, label: 'Poor', color: '#d9534f' },
          { threshold: 1.0, label: 'Below average', color: '#f0ad4e' },
          { threshold: 1.1, label: 'Average', color: '#5bc0de' },
          { threshold: 1.25, label: 'Above average', color: '#5cb85c' },
          { threshold: Infinity, label: 'Excellent', color: '#4a8a0f' }
        ]
      };
      const absolute = {
        mode: 'absolute',
        buckets: [
          { threshold: 2.0, label: 'Very Low', color: '#c9302c' },
          { threshold: 3.5, label: 'Low', color: '#f0ad4e' },
          { threshold: 5.0, label: 'Average', color: '#5bc0de' },
          { threshold: 7.0, label: 'High', color: '#5cb85c' },
          { threshold: Infinity, label: 'Outstanding', color: '#4a8a0f' }
        ]
      };
      const cropSpecific = {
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
      };
      // apply saved config/preset if available
      const presets = { relative, absolute, cropSpecific };
      setPresetCache(presets);
      if (savedConfig) {
        try {
          const parsed = JSON.parse(savedConfig);
          setCategoryConfig(parsed);
          setCategoryPreset('custom');
          setCustomConfigText(savedConfig);
        } catch (e) {
          setCategoryConfig(presets[savedPreset] || relative);
          setCategoryPreset(savedPreset || 'relative');
        }
      } else if (savedPreset && presets[savedPreset]) {
        setCategoryConfig(presets[savedPreset]);
        setCategoryPreset(savedPreset);
      } else {
        setCategoryConfig(relative);
      }
  }, []);

  // small in-memory preset cache
  const [presetCache, setPresetCache] = useState({});

  const states = ["Maharashtra","Punjab","Karnataka","Uttar Pradesh","Bihar","Tamil Nadu"];
  const crops = ["Wheat","Rice","Maize","Cotton","Sugarcane"];
  const soils = ["Loamy","Sandy","Clay","Silty","Peaty"];
  const pesticides = ["Type A","Type B","Type C"];

  function handlePredict(e) {
    e.preventDefault();
    // If a backend base URL is configured, try calling the yield prediction
    // API. Fall back to the local heuristic if the call fails or backend is
    // not available. This lets the UI work offline and also use a real
    // service when one is provided.
    const base = import.meta.env.VITE_API_BASE || '';
    const payload = {
      state, crop, soil, fertilizer_quantity: fert, pesticide_type: pestType,
      pesticide_quantity: pestQty, rainfall, sowing_date: sowingDate, harvest_date: harvestDate
    };

    // gather extra features either from structured inputs (preferred) or textarea
    const structuredCount = (expectedFeaturesTotal && expectedFeaturesTotal > 2) ? Math.max(0, expectedFeaturesTotal - 2) : 0;
    if (structuredCount > 0 && extraFields && extraFields.length >= structuredCount) {
      const nums = extraFields.slice(0, structuredCount).map(v => Number(v)).filter(n => Number.isFinite(n));
      if (nums.length) payload.extra_features = nums;
    } else if (extraFeaturesText && extraFeaturesText.trim()) {
      const parts = extraFeaturesText.split(',').map(s => s.trim()).filter(Boolean);
      const nums = parts.map(p => {
        const v = Number(p);
        return Number.isFinite(v) ? v : null;
      }).filter(v => v !== null);
      if (nums.length) payload.extra_features = nums;
    }

    if (base) {
      // Attempt backend POST with JSON payload. Backend returns either a model
      // prediction or the heuristic fallback; we surface model metadata too.
      fetch(`${base}/api/yield/`, {
        method: 'POST',
        headers: { 'Accept': 'application/json', 'Content-Type': 'application/json' },
        body: JSON.stringify(payload)
      }).then(async res => {
                          if (!res.ok) throw new Error(`Server returned ${res.status}`);
                          const data = await res.json();
                          setBackendAvailable(true);
        // backend uses `predicted_yield` and `confidence` names
        setResult({
          predicted: data.predicted_yield ?? data.predicted,
          confidence: data.confidence,
          // accept server-provided category if available
          category: data.category || data.predicted_category || null,
          crop,
          state,
          model_loaded: data.model_loaded,
          model_used: data.model_used,
          model_error: data.model_error,
          expected_features: data.expected_features,
          feature_names: data.feature_names
        });
        if (data.feature_names && Array.isArray(data.feature_names)) {
          setFeatureNames(data.feature_names);
          const total = data.feature_names.length;
          setExpectedFeaturesTotal(total);
          const needed = Math.max(0, total - 2);
          setExtraFields(Array.from({length: needed}).map(()=>''));
          setExtraFieldErrors(Array.from({length: needed}).map(()=>null));
        }
      }).catch(err => {
        console.warn('Backend yield prediction failed, using local heuristic:', err.message);
        setBackendAvailable(false);
        // fallback to local heuristic below
        applyLocalHeuristic();
      });
    } else {
      applyLocalHeuristic();
    }
    // scroll to result
    setTimeout(() => {
      const el = document.getElementById("yield-result");
      if (el) el.scrollIntoView({ behavior: "smooth", block: "center" });
    }, 50);
  }

  function applyLocalHeuristic() {
    const base = { Wheat: 3.2, Rice: 4.0, Maize: 5.5, Cotton: 2.1, Sugarcane: 7.0 }[crop] || 3.0;
    const f = parseFloat(fert) || 0;
    const r = parseFloat(rainfall) || 0;
    const mult = Math.max(0.6, Math.min(1.4, 0.8 + (f / 200) + (r / 2000)));
    const predicted = +(base * mult).toFixed(2);
    const confidence = Math.min(99, Math.round(60 + Math.min(30, f / 5 + r / 50)));
    setResult({ predicted, confidence, crop, state });
    // scroll to result
    setTimeout(() => {
      const el = document.getElementById("yield-result");
      if (el) el.scrollIntoView({ behavior: "smooth", block: "center" });
    }, 50);
  }

  // derive a categorical label for a numeric yield value relative to crop base
  function computeCategory(predicted, cropName) {
    if (predicted === null || predicted === undefined || !Number.isFinite(Number(predicted))) return null;
    const p = Number(predicted);
    const base = { Wheat: 3.2, Rice: 4.0, Maize: 5.5, Cotton: 2.1, Sugarcane: 7.0 }[cropName] || 3.0;
    if (!categoryConfig) return { label: 'Unknown', color: '#999' };
    try {
      if (categoryConfig.mode === 'absolute') {
        for (const b of categoryConfig.buckets) {
          if (p <= b.threshold) return { label: b.label, color: b.color };
        }
      } else if (categoryConfig.mode === 'ratio') {
        const ratio = p / Math.max(0.0001, base);
        for (const b of categoryConfig.buckets) {
          if (ratio <= b.threshold) return { label: b.label, color: b.color };
        }
      } else if (categoryConfig.mode === 'crop') {
        const bands = categoryConfig.map && categoryConfig.map[cropName];
        const labels = categoryConfig.labels || ['Very Poor','Poor','Below average','Average','Above average','Excellent'];
        const colors = categoryConfig.colors || ['#c9302c','#d9534f','#f0ad4e','#5bc0de','#5cb85c','#4a8a0f'];
        const ratio = p / Math.max(0.0001, base);
        if (bands && Array.isArray(bands)) {
          for (let i=0;i<bands.length;i++) {
            if (ratio <= bands[i]) return { label: labels[i], color: colors[i] };
          }
          return { label: labels[labels.length-1], color: colors[colors.length-1] };
        }
      }
    } catch (e) {
      // fallback
      return { label: 'Unknown', color: '#999' };
    }
    return { label: 'Unknown', color: '#999' };
  }

  return (
    <section className="yield-section">
      <div className="container yield-inner">
        <header className="yield-header">
          <h2>Crop Yield Prediction</h2>
          <p>Get AI-powered yield predictions based on your farming inputs</p>
        </header>

        <div className="yield-grid">
          <aside className="yield-side">
            <div className="card small">
              <h4>Step 1: Select Region</h4>
              <p className="muted">Choose your state for contextual data</p>
              <Select
                label="Select State"
                value={state}
                onChange={(e) => setState(e.target.value)}
                options={states}
                placeholder="Choose an Indian state..."
              />
            </div>

            <div className="card small">
              <h4>Agricultural Context</h4>
              <p className="muted">Select a state to view agricultural information</p>
            </div>
          </aside>

          <form className="yield-form card" onSubmit={handlePredict}>
            <h4>Step 2: Enter Your Farming Data</h4>
            <p className="muted">Provide specific details about your farming practices</p>

            {!backendAvailable && (
              <div className="model-warning" style={{background:'#fff7f0',border:'1px solid #ffd2b0',padding:'8px',borderRadius:6,marginBottom:12}}>
                <strong>Note:</strong> No yield prediction service detected. The app will use a local heuristic. To enable real predictions, deploy a yield prediction backend and set <code>VITE_API_BASE</code>.
              </div>
            )}

            <div style={{marginBottom:12}}>
              <label style={{fontSize:13,display:'flex',alignItems:'center',gap:8}}>
                <input type="checkbox" checked={advanced} onChange={(e)=>setAdvanced(e.target.checked)} />
                <span>Show advanced inputs / model upload</span>
              </label>
            </div>

            {advanced && (
              <div className="card" style={{padding:12,marginBottom:12}}>
                <h5>Advanced: Extra features</h5>
                <p className="muted">If your model requires additional numeric features, enter them as a comma-separated list in the same order the model expects.</p>
                <textarea value={extraFeaturesText} onChange={(e)=>setExtraFeaturesText(e.target.value)} placeholder="e.g. 0.12, 3.5, 42" style={{width:'100%',minHeight:60}} />

                {/* structured fields will be rendered below (outside this card) when model_info reports expected features */}

                <h5 style={{marginTop:12}}>Upload model (admin only)</h5>
                <p className="muted">Upload a Keras model (.h5 or .keras). This endpoint requires an authenticated admin account.</p>
                <input id="model-file" type="file" accept=".h5,.keras" />
                <div style={{marginTop:8}}>
                  <button type="button" className="btn" onClick={async ()=>{
                    const base = import.meta.env.VITE_API_BASE || '';
                    if (!base) { setUploadStatus({ok:false,message:'No backend configured (VITE_API_BASE)'}); return; }
                    const input = document.getElementById('model-file');
                    if (!input || !input.files || input.files.length===0) { setUploadStatus({ok:false,message:'No file selected'}); return; }
                    const fd = new FormData();
                    fd.append('model', input.files[0]);
                    try {
                      setUploadStatus({pending:true});
                      const res = await fetch(`${base}/api/yield/upload_model/`, { method: 'POST', body: fd, credentials: 'include' });
                      const j = await res.json();
                      if (!res.ok) {
                        setUploadStatus({ok:false,message: j.model_error || j.error || JSON.stringify(j)});
                      } else {
                        setUploadStatus({ok:true,message: 'Model uploaded', expected: j.expected_features, info: j});
                                    if (typeof j.expected_features === 'number') {
                                      setExpectedFeaturesTotal(j.expected_features);
                                      const needed = Math.max(0, j.expected_features - 2);
                                      setExtraFields(Array.from({length: needed}).map(()=>''));
                                      setExtraFieldErrors(Array.from({length: needed}).map(()=>null));
                                    }
                                    if (j.feature_names && Array.isArray(j.feature_names)) {
                                      setFeatureNames(j.feature_names);
                                      const total = j.feature_names.length;
                                      const needed = Math.max(0, total - 2);
                                      setExtraFields(Array.from({length: needed}).map(()=>''));
                                      setExtraFieldErrors(Array.from({length: needed}).map(()=>null));
                                    }
                      }
                    } catch (err) {
                      setUploadStatus({ok:false,message: err.message});
                    }
                  }}>Upload model</button>
                </div>
                {uploadStatus && (
                  <div style={{marginTop:8,fontSize:13}}>
                    {uploadStatus.pending && <div>Uploading...</div>}
                    {uploadStatus.ok && <div style={{color:'#107010'}}>Upload succeeded. Model expects: {String(uploadStatus.expected)}</div>}
                    {uploadStatus.ok===false && <div style={{color:'#a00000'}}>Upload error: {String(uploadStatus.message)}</div>}
                  </div>
                )}
              </div>
            )}

            {/* Category settings: presets and optional custom JSON */}
            <div className="card" style={{padding:12,marginBottom:12}}>
              <h5>Category settings</h5>
              <p className="muted">Choose how prediction categories are computed and displayed.</p>
              <div style={{display:'flex',gap:8,alignItems:'center',marginBottom:8}}>
                <label style={{fontSize:13}}>Preset:</label>
                <select value={categoryPreset} onChange={(e)=>{
                  const v = e.target.value;
                  setCategoryPreset(v);
                  if (v === 'custom') {
                    // try parse current custom text
                    try {
                      const parsed = JSON.parse(customConfigText || '{}');
                      setCategoryConfig(parsed);
                      setCustomConfigError(null);
                    } catch (err) {
                      setCustomConfigError('Invalid JSON in custom config');
                    }
                  } else {
                    const p = presetCache && presetCache[v];
                    if (p) setCategoryConfig(p);
                  }
                }} className="input select">
                  <option value="relative">Relative (ratio vs crop base)</option>
                  <option value="absolute">Absolute (t/ha bands)</option>
                  <option value="crop">Crop-specific bands</option>
                  <option value="custom">Custom (JSON)</option>
                </select>
              </div>
              {categoryPreset === 'custom' && (
                <div>
                  <p className="muted" style={{marginBottom:6}}>Provide a JSON config. Example:
                    <code style={{display:'block',marginTop:6,background:'#f6f6f6',padding:6}}>{`{"mode":"ratio","buckets":[{"threshold":0.8,"label":"Poor","color":"#d9534f"},{"threshold":1.0,"label":"Average","color":"#5bc0de"},{"threshold":Infinity,"label":"Excellent","color":"#4a8a0f"}]}`}</code>
                  </p>
                  <textarea value={customConfigText} onChange={(e)=>{
                    const v = e.target.value; setCustomConfigText(v);
                    try { const parsed = JSON.parse(v || '{}'); setCategoryConfig(parsed); setCustomConfigError(null); }
                    catch(err){ setCustomConfigError('Invalid JSON'); }
                  }} style={{width:'100%',minHeight:100}} />
                  {customConfigError && <div style={{color:'#a00000',marginTop:6,fontSize:13}}>{customConfigError}</div>}
                </div>
              )}
            </div>

            {/* structured extra feature inputs if the loaded model expects more features */}
            {advanced && expectedFeaturesTotal && expectedFeaturesTotal > 2 && (
              <div className="card" style={{padding:12,marginBottom:12}}>
                <h5>Model expects additional features</h5>
                <p className="muted">This model expects <strong>{expectedFeaturesTotal}</strong> features in total. The first two (fertilizer, rainfall) are collected above — please provide the remaining <strong>{expectedFeaturesTotal - 2}</strong> numeric values in order.</p>
                <div style={{display:'grid',gridTemplateColumns:'1fr 1fr',gap:8}}>
                  {Array.from({length: Math.max(0, expectedFeaturesTotal - 2)}).map((_, idx) => (
                    <label className="field" key={idx}>
                      <div className="field-label">{featureNames && featureNames[idx + 2] ? featureNames[idx + 2] : `Extra feature #${idx + 1} (pos ${idx + 3})`}</div>
                      <input className="input" value={extraFields[idx] || ''} onChange={(e)=>{
                        const copy = extraFields.slice();
                        copy[idx] = e.target.value;
                        setExtraFields(copy);
                        const errs = (extraFieldErrors || []).slice();
                        errs[idx] = validateExtraField(e.target.value);
                        setExtraFieldErrors(errs);
                      }} placeholder={featureNames && featureNames[idx + 2] ? `value for ${featureNames[idx + 2]}` : `value for feature ${idx + 3}`} />
                      {extraFieldErrors && extraFieldErrors[idx] && (
                        <div style={{color:'#a00000',fontSize:12,marginTop:6}}>{extraFieldErrors[idx]}</div>
                      )}
                    </label>
                  ))}
                </div>
                <div style={{marginTop:8,fontSize:12,color:'#444'}}>If you don't have values for these features you can leave them blank and the server will fall back to heuristics.</div>
              </div>
            )}

            {/* If backend is present but model failed to be used, show a diagnostic banner */}
            {result && result.model_loaded && !result.model_used && (
                <div className="model-warning" style={{background:'#fffbe8',border:'1px solid #ffe7a8',padding:'8px',borderRadius:6,marginBottom:12}}>
                  <strong>Model loaded but prediction unavailable.</strong>
                  {result.expected_features && (
                    <div style={{marginTop:6,fontSize:13}}>
                      <strong>Model expects:</strong> {result.expected_features} feature(s).
                      <div style={{fontSize:12,color:'#444',marginTop:6}}>This model requires additional inputs not provided by the simple form. You can either supply a model that accepts the 2-field input (fertilizer + rainfall) or extend the form to include the required features.</div>
                    </div>
                  )}
                  {result.model_error && <div style={{marginTop:8,whiteSpace:'pre-wrap',fontSize:12,color:'#333'}}>{String(result.model_error).slice(0,600)}</div>}
                  <div style={{marginTop:6,fontSize:12}}><em>Falling back to local heuristic.</em></div>
                </div>
            )}

            <div className="two-col">
              <Select label="Crop Type" value={crop} onChange={(e)=>setCrop(e.target.value)} options={crops} placeholder="Select crop" />
              <Select label="Soil Type" value={soil} onChange={(e)=>setSoil(e.target.value)} options={soils} placeholder="Select soil type" />
            </div>

            <div className="two-col">
              <TextField label="Fertilizer Quantity (kg/acre)" value={fert} onChange={(e)=>setFert(e.target.value)} placeholder="e.g., 50" />
              <Select label="Pesticide Type" value={pestType} onChange={(e)=>setPestType(e.target.value)} options={pesticides} placeholder="Select pesticide" />
            </div>

            <div className="two-col">
              <TextField label="Pesticide Quantity (L/acre)" value={pestQty} onChange={(e)=>setPestQty(e.target.value)} placeholder="e.g., 2" />
              <TextField label="Actual Rainfall (mm)" value={rainfall} onChange={(e)=>setRainfall(e.target.value)} placeholder="e.g., 850" />
            </div>

            <div className="two-col">
              <TextField label="Sowing Date" value={sowingDate} onChange={(e)=>setSowingDate(e.target.value)} placeholder="dd-mm-yyyy" type="date" />
              <TextField label="Expected Harvest Date" value={harvestDate} onChange={(e)=>setHarvestDate(e.target.value)} placeholder="dd-mm-yyyy" type="date" />
            </div>

              <div className="form-actions">
              <button type="submit" className="btn btn-predict" disabled={(extraFieldErrors || []).some(e=>!!e)}>
                <svg className="icon" width="18" height="18" viewBox="0 0 24 24" fill="none" xmlns="http://www.w3.org/2000/svg" aria-hidden>
                  <path d="M3 17l6-6 4 4 8-8" stroke="#fff" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round"/>
                </svg>
                <span>Predict Yield</span>
              </button>
            </div>

            {result && (
              <div id="yield-result" className="result-card">
                <h5>Prediction Result</h5>
                <p>
                  Estimated yield for <strong>{result.crop || "your crop"}</strong> in <strong>{result.state || "your state"}</strong>:
                </p>
                <div className="result-numbers">
                  <div style={{display:'flex',flexDirection:'column'}}>
                    <div className="predicted">{result.predicted} t/ha</div>
                    <div className="confidence">Confidence: {result.confidence}%</div>
                  </div>
                  <div style={{display:'flex',flexDirection:'column',alignItems:'flex-end',gap:8}}>
                    {/* show server-provided category first, otherwise compute one client-side */}
                    { (result.category || computeCategory(result.predicted, result.crop)) && (
                      (() => {
                        const cat = result.category ? { label: result.category, color: '#2b8cbe' } : computeCategory(result.predicted, result.crop);
                        return (
                          <div style={{display:'inline-flex',alignItems:'center',gap:8}}>
                            <div style={{padding:'6px 10px',borderRadius:16,background:cat.color,color:'#fff',fontWeight:600,fontSize:13}}>{cat.label}</div>
                          </div>
                        );
                      })()
                    ) }
                  </div>
                </div>
                <p className="note muted">This is a demo prediction based on simple heuristics. Use real models for production.</p>
              </div>
            )}
          </form>
        </div>
      </div>
    </section>
  );
}
