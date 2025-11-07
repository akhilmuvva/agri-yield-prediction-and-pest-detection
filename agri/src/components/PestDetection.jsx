import React, { useState, useEffect } from "react";
import "../styles/pest.css";

export default function PestDetection() {
  const [file, setFile] = useState(null);
  const [preview, setPreview] = useState(null);
  const [crop, setCrop] = useState("");
  const [location, setLocation] = useState("");
  const [result, setResult] = useState(null);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState(null);
  const [modelLoaded, setModelLoaded] = useState(true);

  const crops = ["Wheat","Rice","Maize","Cotton","Sugarcane"];

  function handleFile(e) {
    const f = e.target.files && e.target.files[0];
    if (!f) return;
    setFile(f);
    const url = URL.createObjectURL(f);
    setPreview(url);
  }

  function handleDetect(e) {
    e.preventDefault();
    if (!file) {
      alert("Please upload an image first.");
      return;
    }
    // Try calling backend API first. Backend base URL can be set via VITE_API_BASE (e.g. http://localhost:5000)
    const base = import.meta.env.VITE_API_BASE || '';
    const endpoint = `${base}/api/detect`;

    const form = new FormData();
    form.append('image', file);
    form.append('crop', crop);
    form.append('location', location);

    setLoading(true);
    setError(null);

    fetch(endpoint, { method: 'POST', body: form })
      .then(async res => {
        if (!res.ok) {
          const text = await res.text().catch(()=>null);
          throw new Error(text || `Request failed with ${res.status}`);
        }
        return res.json();
      })
      .then(data => {
        // Expect backend to return { pest, confidence, severity, recommendations }
        setResult({ pest: data.pest || data.label || 'Unknown', confidence: data.confidence || data.score || 0, severity: data.severity || 'N/A', recommendations: data.recommendations || [] , crop, location });
      })
      .catch(err => {
        // If backend unavailable or error, fallback to the existing mock behavior
        console.warn('Backend detection failed, falling back to mock:', err.message);
        const pests = ["Aphid", "Leaf Miner", "Army Worm", "Stem Borer", "Thrips"];
        const pest = pests[Math.floor(Math.random() * pests.length)];
        const confidence = Math.round(70 + Math.random() * 25);
        const severityLevels = ["Low","Moderate","High"];
        const severity = severityLevels[Math.floor(Math.random() * severityLevels.length)];
        setResult({ pest, confidence, severity, crop, location });
        setError(err.message);
      })
      .finally(()=> setLoading(false));
  }

  useEffect(()=>{
    // Check backend model status so UI can show if inference is available
    const base = import.meta.env.VITE_API_BASE || '';
    const statusUrl = `${base}/api/status`;
    fetch(statusUrl).then(async res => {
      if (!res.ok) return setModelLoaded(false);
      const data = await res.json().catch(()=>({model_loaded:false}));
      setModelLoaded(Boolean(data.model_loaded));
    }).catch(err => { console.warn('Status check failed', err); setModelLoaded(false); });
  },[])

  return (
    <section className="pest-section">
      <div className="container pest-inner">
        <header className="pest-header">
          <h2>Pest Detection</h2>
          <p>Upload crop images for AI-powered pest identification and treatment recommendations</p>
        </header>

        <div className="pest-grid">
          {!modelLoaded && (
            <div className="model-status-banner" style={{background:'#fff4e5',border:'1px solid #ffd7a8',padding:'8px',borderRadius:6,marginBottom:12}}>
              <strong>Model unavailable:</strong> Real inference is disabled. Uploads will be saved and mock detection may be used until a model is provided.
            </div>
          )}
          <form className="card upload-card" onSubmit={handleDetect}>
            <h4>Upload Crop Image</h4>
            <p className="muted">Take a clear photo of affected leaves or crops</p>

            <label className="upload-box">
              {preview ? (
                <img src={preview} alt="upload preview" className="preview" />
              ) : (
                <div className="upload-empty">
                  <svg width="40" height="40" viewBox="0 0 24 24" fill="none" aria-hidden>
                    <path d="M12 3v12" stroke="#2f8f3b" strokeWidth="1.6" strokeLinecap="round" strokeLinejoin="round"/>
                    <path d="M7 8l5-5 5 5" stroke="#2f8f3b" strokeWidth="1.6" strokeLinecap="round" strokeLinejoin="round"/>
                    <path d="M21 21H3" stroke="#2f8f3b" strokeWidth="1.6" strokeLinecap="round" strokeLinejoin="round"/>
                  </svg>
                  <div className="upload-text">Click to upload image</div>
                  <div className="upload-sub muted">PNG, JPG up to 5MB</div>
                </div>
              )}
              <input type="file" accept="image/*" onChange={handleFile} className="file-input" />
            </label>

            <label className="field">
              <div className="field-label">Crop Type</div>
              <select value={crop} onChange={(e)=>setCrop(e.target.value)} className="input select">
                <option value="">Select crop type</option>
                {crops.map(c => <option key={c} value={c}>{c}</option>)}
              </select>
            </label>

            <label className="field">
              <div className="field-label">Location/District</div>
              <input className="input" value={location} onChange={(e)=>setLocation(e.target.value)} placeholder="e.g., Guntur" />
            </label>

            <div className="form-actions">
              <button type="submit" className="btn btn-detect" disabled={loading}> 
                <svg width="16" height="16" viewBox="0 0 24 24" fill="none" aria-hidden>
                  <path d="M12 2v4" stroke="#fff" strokeWidth="1.6" strokeLinecap="round" strokeLinejoin="round"/>
                  <circle cx="12" cy="12" r="3" stroke="#fff" strokeWidth="1.6"/>
                </svg>
                <span>{loading ? 'Detecting...' : 'Detect Pest'}</span>
              </button>
            </div>
          </form>

          <div className="card result-card">
            {!result ? (
              <div className="no-result">
                <svg width="48" height="48" viewBox="0 0 24 24" fill="none" aria-hidden>
                  <path d="M12 2v4" stroke="#2f8f3b" strokeWidth="1.6" strokeLinecap="round" strokeLinejoin="round"/>
                  <circle cx="12" cy="12" r="6" stroke="#2f8f3b" strokeWidth="1.6"/>
                </svg>
                <h4>No Detection Yet</h4>
                <p className="muted">Upload a crop image and fill in the details to get pest detection results</p>
                {error && <p className="muted" style={{color:'crimson'}}>Backend error: {error} — showing mock result on failure.</p>}
              </div>
            ) : (
              <div className="detected">
                <h4>Detection Result</h4>
                <div className="detected-grid">
                  <div className="detected-image">
                    {preview ? <img src={preview} alt="detected" /> : <div className="placeholder"/>}
                  </div>
                  <div className="detected-info">
                    <p className="muted">Crop: <strong>{result.crop || 'N/A'}</strong></p>
                    <p className="muted">Location: <strong>{result.location || 'N/A'}</strong></p>
                    <h3 className="pest-name">{result.pest}</h3>
                    <p className="severity">Severity: <strong>{result.severity}</strong></p>
                    <p className="confidence">Confidence: <strong>{result.confidence}%</strong></p>

                    <div className="recommend">
                      <h5>Recommended Action</h5>
                      <ul>
                        <li>Isolate affected area</li>
                        <li>Use targeted pesticide treatment</li>
                        <li>Monitor for 7 days and re-check</li>
                      </ul>
                    </div>
                  </div>
                </div>
              </div>
            )}
          </div>
        </div>
      </div>
    </section>
  );
}
