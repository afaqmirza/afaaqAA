import React, { useState, useEffect, useRef } from 'react';

const ToolCard = ({ icon, title, desc, delay, variant = "", onClick }) => (
  <div className={`card reveal-up-card delay-${delay} ${variant}`}>
    <div className="card-icon reveal-scale">{icon}</div>
    <h3>{title}</h3>
    <p>{desc}</p>
    <button className="btn btn-primary" onClick={() => onClick(title)}>Launch Tool</button>
  </div>
);

const Counter = ({ end, duration, suffix = "", isFloat = false }) => {
  const [count, setCount] = useState(0);
  const counterRef = useRef(null);

  useEffect(() => {
    let observer;
    let hasAnimated = false;
    let intervalId = null;
    
    if (counterRef.current) {
      observer = new IntersectionObserver((entries) => {
        if (entries[0].isIntersecting && !hasAnimated) {
          hasAnimated = true;
          const steps = 60; 
          const stepTime = Math.max(duration / steps, 16); 
          let currentStep = 0;
          
          intervalId = setInterval(() => {
            currentStep++;
            const progress = currentStep / steps;
            const currentVal = progress * end;
            
            if (currentStep >= steps) {
              setCount(end);
              clearInterval(intervalId);
            } else {
              setCount(isFloat ? currentVal : Math.floor(currentVal));
            }
          }, stepTime);
        }
      }, { threshold: 0.1 });
      observer.observe(counterRef.current);
    }
    return () => {
      if (observer && counterRef.current) observer.unobserve(counterRef.current);
      if (intervalId) clearInterval(intervalId);
    };
  }, [end, duration, isFloat]);

  let formattedCount = count;
  if (isFloat) {
    formattedCount = count.toFixed(1);
  } else if (count >= 1000) {
    formattedCount = count.toLocaleString();
  }
  
  return (
    <div ref={counterRef} className="stat-number">
      {formattedCount}{suffix}
    </div>
  );
};

const ScrollSequence = () => {
  const canvasRef = useRef(null);
  const containerRef = useRef(null);
  const [images, setImages] = useState([]);
  
  useEffect(() => {
    const frameCount = 50;
    const loadedImages = [];
    let loadedCount = 0;
    
    for (let i = 1; i <= frameCount; i++) {
      const img = new Image();
      const frameNumber = i.toString().padStart(3, '0');
      img.src = `/ezgif-frame-${frameNumber}.jpg`;
      img.onload = () => {
        loadedCount++;
        if (loadedCount === frameCount && canvasRef.current) {
          const ctx = canvasRef.current.getContext('2d');
          const canvas = canvasRef.current;
          const hRatio = canvas.width / loadedImages[0].width;
          const vRatio = canvas.height / loadedImages[0].height;
          const ratio = Math.max(hRatio, vRatio);
          const centerShift_x = (canvas.width - loadedImages[0].width * ratio) / 2;
          const centerShift_y = (canvas.height - loadedImages[0].height * ratio) / 2;
          ctx.drawImage(loadedImages[0], 0, 0, loadedImages[0].width, loadedImages[0].height,
                        centerShift_x, centerShift_y, loadedImages[0].width * ratio, loadedImages[0].height * ratio);
        }
      };
      loadedImages.push(img);
    }
    setImages(loadedImages);
  }, []);

  useEffect(() => {
    const handleScroll = () => {
      if (!containerRef.current || !canvasRef.current || images.length === 0) return;
      
      const scrollTop = document.documentElement.scrollTop;
      const containerRect = containerRef.current.getBoundingClientRect();
      const elementTop = containerRect.top + scrollTop;
      const elementHeight = containerRect.height;
      const windowHeight = window.innerHeight;
      
      const scrollProgress = (window.scrollY - elementTop) / (elementHeight - windowHeight);
      
      let frameIndex = Math.floor(scrollProgress * 50);
      frameIndex = Math.max(0, Math.min(49, frameIndex)); 
      
      const ctx = canvasRef.current.getContext('2d');
      if (images[frameIndex] && images[frameIndex].complete) {
        ctx.clearRect(0, 0, canvasRef.current.width, canvasRef.current.height);
        const img = images[frameIndex];
        const canvas = canvasRef.current;
        const hRatio = canvas.width / img.width;
        const vRatio = canvas.height / img.height;
        const ratio = Math.max(hRatio, vRatio);
        const centerShift_x = (canvas.width - img.width * ratio) / 2;
        const centerShift_y = (canvas.height - img.height * ratio) / 2;  
        ctx.drawImage(img, 0, 0, img.width, img.height,
                      centerShift_x, centerShift_y, img.width * ratio, img.height * ratio);
      }
    };
    
    window.addEventListener('scroll', handleScroll, { passive: true });
    return () => window.removeEventListener('scroll', handleScroll);
  }, [images]);

  return (
    <section id="demo-scroll" ref={containerRef} style={{ height: '300vh', position: 'relative', background: '#000', padding: 0 }}>
      <div style={{ position: 'sticky', top: 0, height: '100vh', overflow: 'hidden' }}>
        <canvas 
          ref={canvasRef} 
          width={1920} 
          height={1080} 
          style={{ width: '100%', height: '100%', objectFit: 'cover', opacity: 0.7 }}
        />
        <div style={{ position: 'absolute', top: '50%', left: '50%', transform: 'translate(-50%, -50%)', color: 'white', textAlign: 'center', pointerEvents: 'none' }}>
           <h2 className="reveal-up visible" style={{ fontSize: '4rem', textShadow: '0 4px 20px rgba(0,0,0,0.5)', color: '#fff' }}>See It In Action</h2>
           <p className="reveal-up visible delay-100" style={{ fontSize: '1.5rem', color: '#fff', opacity: 0.9 }}>Scroll to explore</p>
        </div>
      </div>
    </section>
  );
};

const ScraperForm = () => {
  const [industry, setIndustry] = useState('');
  const [location, setLocation] = useState('');
  const [limit, setLimit] = useState(10);
  const [loading, setLoading] = useState(false);
  const [results, setResults] = useState([]);
  const [error, setError] = useState(null);

  const handleScrape = async (e) => {
    e.preventDefault();
    setLoading(true);
    setError(null);
    try {
      const response = await fetch(`${API_BASE}/api/scrape`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ industry, location, limit: parseInt(limit) })
      });
      const data = await response.json();
      if (data.status === 'success') {
        setResults(data.data);
      } else {
        setError(data.error || 'Failed to fetch results');
      }
    } catch (err) {
      setError('Connection to scraper backend failed. Make sure the Python server is running.');
    } finally {
      setLoading(false);
    }
  };

  return (
    <div style={{ padding: '2rem', height: '100%', overflowY: 'auto' }}>
      <div style={{ marginBottom: '2rem' }}>
        <h2 style={{ fontSize: '1.5rem', marginBottom: '0.5rem' }}>Google Maps Business Scraper</h2>
        <p style={{ color: 'var(--text-muted)' }}>Enter industry and location to extract business leads automatically.</p>
      </div>

      <form onSubmit={handleScrape} style={{ display: 'grid', gridTemplateColumns: 'repeat(auto-fit, minmax(200px, 1fr))', gap: '1rem', marginBottom: '2.5rem', alignItems: 'flex-end' }}>
        <div>
          <label style={{ display: 'block', marginBottom: '0.5rem', fontWeight: '600' }}>Industry</label>
          <input 
            type="text" 
            className="form-input" 
            placeholder="e.g. Restaurants" 
            value={industry} 
            onChange={(e) => setIndustry(e.target.value)} 
            required 
            style={{ marginBottom: 0 }}
          />
        </div>
        <div>
          <label style={{ display: 'block', marginBottom: '0.5rem', fontWeight: '600' }}>Location</label>
          <input 
            type="text" 
            className="form-input" 
            placeholder="e.g. New York" 
            value={location} 
            onChange={(e) => setLocation(e.target.value)} 
            required 
            style={{ marginBottom: 0 }}
          />
        </div>
        <div>
          <label style={{ display: 'block', marginBottom: '0.5rem', fontWeight: '600' }}>Limit</label>
          <input 
            type="number" 
            className="form-input" 
            value={limit} 
            onChange={(e) => setLimit(e.target.value)} 
            min="1" 
            max="100"
            style={{ marginBottom: 0 }}
          />
        </div>
        <button type="submit" className="btn btn-primary" disabled={loading} style={{ height: '48px' }}>
          {loading ? '🚀 Scraping...' : 'Start Extraction'}
        </button>
      </form>

      {error && (
        <div style={{ padding: '1rem', background: '#FEF2F2', border: '1px solid #FCA5A5', color: '#B91C1C', borderRadius: '8px', marginBottom: '2rem' }}>
          {error}
        </div>
      )}

      {loading && (
        <div style={{ textAlign: 'center', padding: '3rem' }}>
          <div className="modal-placeholder-icon" style={{ animation: 'bounce 1s infinite' }}>🔍</div>
          <p>Please wait, our bots are scanning Google Maps...<br/><small>(This may take a minute depending on your limit)</small></p>
        </div>
      )}

      {results.length > 0 && (
        <div className="results-container">
          <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: '1.5rem' }}>
            <h3 style={{ fontSize: '1.25rem' }}>Found {results.length} Leads</h3>
            <button className="btn btn-outline" style={{ padding: '0.5rem 1rem' }} onClick={() => {
              const csv = [
                ['Name', 'Address', 'Phone', 'Website', 'Email'].join(','),
                ...results.map(r => [
                  `"${r.name}"`, 
                  `"${r.address}"`, 
                  `"${r.phone}"`, 
                  `"${r.website}"`, 
                  `"${r.email}"`
                ].join(','))
              ].join('\n');
              const blob = new Blob([csv], { type: 'text/csv' });
              const url = window.URL.createObjectURL(blob);
              const a = document.createElement('a');
              a.setAttribute('hidden', '');
              a.setAttribute('href', url);
              a.setAttribute('download', 'scraped_leads.csv');
              document.body.appendChild(a);
              a.click();
              document.body.removeChild(a);
            }}>📥 Export CSV</button>
          </div>
          <div style={{ display: 'grid', gridTemplateColumns: '1fr', gap: '1rem' }}>
            {results.map((biz, idx) => (
              <div key={idx} style={{ background: 'white', padding: '1.5rem', borderRadius: '12px', border: '1px solid #E2E8F0', transition: 'all 0.3s' }}>
                <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'flex-start' }}>
                  <div>
                    <h4 style={{ fontSize: '1.1rem', marginBottom: '0.25rem' }}>{biz.name}</h4>
                    <p style={{ fontSize: '0.9rem', color: 'var(--text-muted)', marginBottom: '0.75rem' }}>📍 {biz.address}</p>
                  </div>
                  {biz.rating && <span style={{ background: '#FEF3C7', color: '#92400E', padding: '2px 8px', borderRadius: '4px', fontSize: '0.8rem', fontWeight: '700' }}>⭐ {biz.rating}</span>}
                </div>
                <div style={{ display: 'flex', gap: '1.5rem', flexWrap: 'wrap', fontSize: '0.9rem' }}>
                  {biz.phone && <span>📞 <strong>{biz.phone}</strong></span>}
                  {biz.email && <span>📧 <strong>{biz.email}</strong></span>}
                  {biz.website && <a href={biz.website} target="_blank" rel="noreferrer" style={{ color: 'var(--primary)', textDecoration: 'none' }}>🌐 Visit Website</a>}
                </div>
              </div>
            ))}
          </div>
        </div>
      )}
    </div>
  );
};

const TranslatorForm = () => {
  const [file, setFile] = useState(null);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState(null);
  const [success, setSuccess] = useState(false);

  const handleFileChange = (e) => {
    setFile(e.target.files[0]);
    setError(null);
    setSuccess(false);
  };

  const handleTranslate = async (e) => {
    e.preventDefault();
    if (!file) return;
    
    setLoading(true);
    setError(null);
    setSuccess(false);
    
    const formData = new FormData();
    formData.append('file', file);
    
    try {
      const response = await fetch(`${API_BASE}/api/translate`, {
        method: 'POST',
        body: formData
      });
      
      if (response.ok) {
        const blob = await response.blob();
        const url = window.URL.createObjectURL(blob);
        const a = document.createElement('a');
        a.href = url;
        a.download = `translated_${file.name}`;
        document.body.appendChild(a);
        a.click();
        window.URL.revokeObjectURL(url);
        setSuccess(true);
      } else {
        const data = await response.json();
        setError(data.error || 'Translation failed');
      }
    } catch (err) {
      setError('Connection to backend failed.');
    } finally {
      setLoading(false);
    }
  };

  return (
    <div style={{ padding: '2rem', textAlign: 'center' }}>
      <div className="card-icon" style={{ fontSize: '4rem', marginBottom: '1.5rem' }}>🌍</div>
      <h2 style={{ marginBottom: '1rem' }}>Excel Batch Translator</h2>
      <p style={{ color: 'var(--text-muted)', marginBottom: '2rem' }}>
        Upload an Excel file to translate the first two columns to Urdu automatically.
      </p>
      
      <form onSubmit={handleTranslate} style={{ display: 'flex', flexDirection: 'column', alignItems: 'center', gap: '1.5rem' }}>
        <div style={{ 
          border: '2px dashed #E2E8F0', 
          padding: '2rem', 
          borderRadius: '12px', 
          width: '100%', 
          maxWidth: '400px',
          background: '#F8FAFC',
          cursor: 'pointer'
        }} onClick={() => document.getElementById('fileInput').click()}>
          <input 
            type="file" 
            id="fileInput" 
            style={{ display: 'none' }} 
            onChange={handleFileChange} 
            accept=".xlsx, .xls"
          />
          {file ? (
            <div style={{ color: 'var(--primary)', fontWeight: '600' }}>📄 {file.name}</div>
          ) : (
            <div style={{ color: '#94A3B8' }}>Click to select or drag & drop Excel file</div>
          )}
        </div>
        
        <button 
          type="submit" 
          className="btn btn-primary" 
          disabled={!file || loading}
          style={{ width: '100%', maxWidth: '400px', height: '50px' }}
        >
          {loading ? '⏳ Translating...' : 'Start Translation'}
        </button>
      </form>
      
      {error && <div style={{ color: '#EF4444', marginTop: '1rem' }}>❌ {error}</div>}
      {success && <div style={{ color: '#10B981', marginTop: '1rem' }}>✅ Translation complete! Download started.</div>}
    </div>
  );
};

const ForgeBanner = ({ direction }) => {
  const [isVisible, setIsVisible] = useState(false);
  
  useEffect(() => {
    const handleScroll = () => {
      if (window.scrollY > 300) {
        setIsVisible(true);
      } else {
        setIsVisible(false);
      }
    };
    window.addEventListener('scroll', handleScroll);
    return () => window.removeEventListener('scroll', handleScroll);
  }, []);

  if (!isVisible) return null;

  return (
    <div className={`forge-banner ${direction === 'up' ? 'modern' : 'plain'}`}>
      Welcome to Tools Forge
    </div>
  );
};

const ExcelMergerForm = () => {
  const [files, setFiles] = useState([]);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState(null);
  const [success, setSuccess] = useState(false);

  const handleFileChange = (e) => {
    setFiles([...e.target.files]);
    setError(null);
    setSuccess(false);
  };

  const handleMerge = async (e) => {
    e.preventDefault();
    if (files.length < 2) {
      setError('Please select at least 2 files to merge.');
      return;
    }
    
    setLoading(true);
    setError(null);
    setSuccess(false);
    
    const formData = new FormData();
    files.forEach(file => {
      formData.append('files', file);
    });
    
    try {
      const response = await fetch(`${API_BASE}/api/merge-excel`, {
        method: 'POST',
        body: formData
      });
      
      if (response.ok) {
        const blob = await response.blob();
        const url = window.URL.createObjectURL(blob);
        const a = document.createElement('a');
        a.href = url;
        a.download = `merged_excel_${new Date().getTime()}.xlsx`;
        document.body.appendChild(a);
        a.click();
        window.URL.revokeObjectURL(url);
        setSuccess(true);
      } else {
        const data = await response.json();
        setError(data.error || 'Merge failed');
      }
    } catch (err) {
      setError('Connection to backend failed.');
    } finally {
      setLoading(false);
    }
  };

  return (
    <div style={{ padding: '2rem', textAlign: 'center' }}>
      <div className="card-icon" style={{ fontSize: '4rem', marginBottom: '1.5rem' }}>📊</div>
      <h2 style={{ marginBottom: '1rem' }}>Excel Merger Tool</h2>
      <p style={{ color: 'var(--text-muted)', marginBottom: '2rem' }}>
        Combine multiple Excel spreadsheets into one master file instantly.
      </p>
      
      <form onSubmit={handleMerge} style={{ display: 'flex', flexDirection: 'column', alignItems: 'center', gap: '1.5rem' }}>
        <div style={{ 
          border: '2px dashed #E2E8F0', 
          padding: '2rem', 
          borderRadius: '12px', 
          width: '100%', 
          maxWidth: '500px',
          background: '#F8FAFC',
          cursor: 'pointer'
        }} onClick={() => document.getElementById('mergeFileInput').click()}>
          <input 
            type="file" 
            id="mergeFileInput" 
            style={{ display: 'none' }} 
            onChange={handleFileChange} 
            accept=".xlsx, .xls"
            multiple
          />
          {files.length > 0 ? (
            <div style={{ textAlign: 'left' }}>
              <div style={{ color: 'var(--primary)', fontWeight: '600', marginBottom: '0.5rem' }}>Selected {files.length} files:</div>
              <ul style={{ fontSize: '0.85rem', color: '#64748B', listStyle: 'none', padding: 0 }}>
                {files.slice(0, 5).map((f, i) => <li key={i}>✅ {f.name}</li>)}
                {files.length > 5 && <li>...and {files.length - 5} more</li>}
              </ul>
            </div>
          ) : (
            <div style={{ color: '#94A3B8' }}>Select 2 or more Excel files to combine</div>
          )}
        </div>
        
        <button 
          type="submit" 
          className="btn btn-primary" 
          disabled={files.length < 2 || loading}
          style={{ width: '100%', maxWidth: '500px', height: '50px' }}
        >
          {loading ? '⏳ Merging Files...' : `Merge ${files.length} Files`}
        </button>
      </form>
      
      {error && <div style={{ color: '#EF4444', marginTop: '1rem' }}>❌ {error}</div>}
      {success && <div style={{ color: '#10B981', marginTop: '1rem' }}>✅ Files merged successfully! Download started.</div>}
    </div>
  );
};

const QRCodeForm = () => {
  const [text, setText] = useState('');
  const [loading, setLoading] = useState(false);
  const [qrCode, setQrCode] = useState(null);
  const [error, setError] = useState(null);

  const handleGenerate = async (e) => {
    e.preventDefault();
    if (!text) return;
    
    setLoading(true);
    setError(null);
    setQrCode(null);
    
    try {
      const response = await fetch(`${API_BASE}/api/generate-qr`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ text })
      });
      
      const data = await response.json();
      if (data.status === 'success') {
        setQrCode(data.image);
      } else {
        setError(data.error || 'Generation failed');
      }
    } catch (err) {
      setError('Connection to backend failed.');
    } finally {
      setLoading(false);
    }
  };

  return (
    <div style={{ padding: '2rem', textAlign: 'center' }}>
      <div className="card-icon" style={{ fontSize: '4rem', marginBottom: '1.5rem' }}>📱</div>
      <h2 style={{ marginBottom: '1rem' }}>QR Code Generator</h2>
      <p style={{ color: 'var(--text-muted)', marginBottom: '2rem' }}>
        Convert any URL or text into a professional QR code instantly.
      </p>
      
      <form onSubmit={handleGenerate} style={{ display: 'flex', flexDirection: 'column', alignItems: 'center', gap: '1.5rem', marginBottom: '2rem' }}>
        <input 
          type="text" 
          className="form-input" 
          placeholder="Paste URL or text here..." 
          value={text} 
          onChange={(e) => setText(e.target.value)} 
          required 
          style={{ width: '100%', maxWidth: '400px' }}
        />
        <button 
          type="submit" 
          className="btn btn-primary" 
          disabled={loading}
          style={{ width: '100%', maxWidth: '400px', height: '50px' }}
        >
          {loading ? '⏳ Generating...' : 'Generate QR Code'}
        </button>
      </form>
      
      {qrCode && (
        <div style={{ display: 'flex', flexDirection: 'column', alignItems: 'center', gap: '1rem' }}>
          <div style={{ padding: '1rem', background: 'white', borderRadius: '12px', boxShadow: '0 4px 20px rgba(0,0,0,0.1)' }}>
            <img src={`data:image/png;base64,${qrCode}`} alt="QR Code" style={{ width: '200px', height: '200px' }} />
          </div>
          <button className="btn btn-outline" onClick={() => {
            const link = document.createElement('a');
            link.href = `data:image/png;base64,${qrCode}`;
            link.download = 'qrcode.png';
            link.click();
          }}>📥 Download PNG</button>
        </div>
      )}
      
      {error && <div style={{ color: '#EF4444', marginTop: '1rem' }}>❌ {error}</div>}
    </div>
  );
};

export default function AutoToolsPro() {
  const API_BASE = window.location.hostname === 'localhost' ? 'http://localhost:5001' : '';
  const [scrolled, setScrolled] = useState(false);
  const [menuOpen, setMenuOpen] = useState(false);
  const [modalOpen, setModalOpen] = useState(false);
  const [currentTool, setCurrentTool] = useState(null);

  const [scrollDirection, setScrollDirection] = useState('down');
  const [lastScrollY, setLastScrollY] = useState(0);

  useEffect(() => {
    const handleScroll = () => {
      const currentScrollY = window.scrollY;
      if (currentScrollY > lastScrollY) {
        setScrollDirection('down');
      } else {
        setScrollDirection('up');
      }
      setLastScrollY(currentScrollY);
      setScrolled(currentScrollY > 20);
    };
    window.addEventListener('scroll', handleScroll);
    return () => window.removeEventListener('scroll', handleScroll);
  }, [lastScrollY]);

  useEffect(() => {
    const observer = new IntersectionObserver((entries) => {
      entries.forEach(entry => {
        if (entry.isIntersecting) {
          entry.target.classList.add('visible');
        }
      });
    }, { threshold: 0.1 });

    const animatedElements = document.querySelectorAll('.reveal-up, .reveal-up-card, .reveal-scale, .how-line-fill');
    animatedElements.forEach(el => observer.observe(el));

    return () => {
      animatedElements.forEach(el => observer.unobserve(el));
    };
  }, []); // Empty dependency array as we run once on mount

  const openModal = (toolName) => {
    setCurrentTool(toolName);
    setModalOpen(true);
  };

  const closeModal = () => {
    setModalOpen(false);
    setCurrentTool(null);
  };

  useEffect(() => {
    const handleKeyDown = (e) => {
      if (e.key === 'Escape') closeModal();
    };
    if (modalOpen) {
      document.addEventListener('keydown', handleKeyDown);
      document.body.style.overflow = 'hidden';
    } else {
      document.body.style.overflow = 'auto';
    }
    return () => document.removeEventListener('keydown', handleKeyDown);
  }, [modalOpen]);

  const styles = `
@import url('https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600&family=Plus+Jakarta+Sans:wght@500;600;700;800&display=swap');

:root {
  --primary: #2563EB;
  --primary-hover: #1D4ED8;
  --bg-white: #FFFFFF;
  --bg-gray: #F8FAFC;
  --bg-dark-gray: #F1F5F9;
  --text-main: #0F172A;
  --text-muted: #64748B;
  --font-heading: 'Plus Jakarta Sans', sans-serif;
  --font-body: 'Inter', sans-serif;
}

html {
  scroll-behavior: smooth;
}

body {
  margin: 0;
  padding: 0;
  font-family: var(--font-body);
  color: var(--text-main);
  background-color: var(--bg-white);
  overflow-x: hidden;
}

h1, h2, h3, h4, h5, h6 {
  font-family: var(--font-heading);
  margin: 0;
}

.reveal-up {
  opacity: 0;
  transform: translateY(40px);
  transition: opacity 0.6s ease-out, transform 0.6s ease-out;
}
.reveal-up-card {
  opacity: 0;
  transform: translateY(60px);
  transition: opacity 0.6s ease-out, transform 0.6s ease-out;
}
.reveal-scale {
  opacity: 0;
  transform: scale(0.8);
  transition: opacity 0.6s ease-out, transform 0.6s ease-out;
}
.reveal-up.visible, .reveal-up-card.visible, .reveal-scale.visible {
  opacity: 1;
  transform: translateY(0) scale(1);
}

.delay-0 { transition-delay: 0ms; }
.delay-100 { transition-delay: 100ms; }
.delay-200 { transition-delay: 200ms; }
.delay-300 { transition-delay: 300ms; }
.delay-400 { transition-delay: 400ms; }
.delay-500 { transition-delay: 500ms; }
.delay-600 { transition-delay: 600ms; }

.navbar {
  position: fixed;
  top: 0;
  width: 100%;
  background: var(--bg-white);
  z-index: 1000;
  display: flex;
  justify-content: space-between;
  align-items: center;
  padding: 1.5rem 5%;
  box-sizing: border-box;
  transition: box-shadow 0.3s ease, padding 0.3s ease;
}
.navbar.scrolled {
  box-shadow: 0 4px 6px -1px rgba(0, 0, 0, 0.05);
  padding: 1rem 5%;
}
.nav-logo {
  font-family: var(--font-heading);
  font-size: 1.5rem;
  font-weight: 700;
  color: var(--primary);
  text-decoration: none;
}
.nav-links {
  display: flex;
  gap: 2rem;
}
.nav-links a {
  text-decoration: none;
  color: var(--text-main);
  font-weight: 500;
  transition: color 0.2s;
  cursor: pointer;
}
.nav-links a:hover {
  color: var(--primary);
}
.hamburger {
  display: none;
  font-size: 1.5rem;
  background: none;
  border: none;
  cursor: pointer;
}

section {
  padding: 6rem 5%;
  box-sizing: border-box;
}
.section-title {
  text-align: center;
  font-size: 2.5rem;
  margin-bottom: 3rem;
  color: var(--text-main);
}
.bg-white { background-color: var(--bg-white); }
.bg-gray { background-color: var(--bg-gray); }
.bg-dark-gray { background-color: var(--bg-dark-gray); }

.hero {
  height: 100vh;
  display: flex;
  flex-direction: column;
  justify-content: center;
  align-items: center;
  text-align: center;
  position: relative;
  overflow: hidden;
  padding-top: 80px;
}
@keyframes gradient-shift {
  0% { background-position: 0% center; }
  100% { background-position: 200% center; }
}
@keyframes wiggle {
  0%, 100% { transform: rotate(-3deg); }
  50% { transform: rotate(3deg); }
}
.hero h1 {
  font-size: 4rem;
  font-weight: 800;
  margin-bottom: 1.5rem;
  z-index: 2;
  position: relative;
  background: linear-gradient(to right, #2563EB, #8B5CF6, #EC4899, #2563EB);
  -webkit-background-clip: text;
  -webkit-text-fill-color: transparent;
  background-size: 200% auto;
  animation: gradient-shift 3s infinite linear;
}
.dancing-text {
  display: inline-block;
  animation: wiggle 2s infinite ease-in-out;
}
.hero p {
  font-size: 1.25rem;
  color: var(--text-muted);
  max-width: 600px;
  margin-bottom: 2.5rem;
  z-index: 2;
  line-height: 1.6;
}
.hero-btns {
  display: flex;
  gap: 1rem;
  z-index: 2;
}
.btn {
  padding: 0.875rem 2rem;
  border-radius: 8px;
  font-size: 1rem;
  font-weight: 600;
  font-family: var(--font-body);
  cursor: pointer;
  transition: all 0.2s;
  border: none;
  outline: none;
}
.btn-primary {
  background: var(--primary);
  color: white;
}
.btn-primary:hover {
  background: var(--primary-hover);
  transform: translateY(-2px);
  box-shadow: 0 4px 12px rgba(37, 99, 235, 0.3);
}
.btn-outline {
  background: transparent;
  color: var(--primary);
  border: 2px solid var(--primary);
}
.btn-outline:hover {
  background: var(--primary);
  color: white;
  transform: translateY(-2px);
}

.scroll-indicator {
  position: absolute;
  bottom: 2rem;
  left: 50%;
  transform: translateX(-50%);
  animation: bounce 2s infinite;
  font-size: 2rem;
  color: var(--primary);
  z-index: 2;
}

@keyframes bounce {
  0%, 20%, 50%, 80%, 100% { transform: translateY(0) translateX(-50%); }
  40% { transform: translateY(-20px) translateX(-50%); }
  60% { transform: translateY(-10px) translateX(-50%); }
}

@keyframes dance {
  0% { transform: translateY(0) scale(1) rotate(0deg); }
  25% { transform: translateY(-30px) scale(1.1) rotate(15deg); }
  50% { transform: translateY(10px) scale(0.9) rotate(-10deg); }
  75% { transform: translateY(-20px) scale(1.05) rotate(5deg); }
  100% { transform: translateY(0) scale(1) rotate(0deg); }
}
.shape {
  position: absolute;
  z-index: 1;
  opacity: 0.15;
}
.shape-1 {
  top: 15%; left: 10%; width: 120px; height: 120px;
  background: linear-gradient(135deg, var(--primary), #8B5CF6);
  border-radius: 30% 70% 70% 30% / 30% 30% 70% 70%;
  animation: dance 5s infinite cubic-bezier(0.4, 0, 0.2, 1);
}
.shape-2 {
  bottom: 15%; right: 10%; width: 180px; height: 180px;
  background: linear-gradient(135deg, #EC4899, var(--primary));
  border-radius: 60% 40% 30% 70% / 60% 30% 70% 40%;
  animation: dance 7s infinite reverse cubic-bezier(0.4, 0, 0.2, 1);
}
.shape-3 {
  top: 20%; right: 20%; width: 80px; height: 80px;
  background: linear-gradient(135deg, #10B981, #3B82F6);
  border-radius: 50%;
  animation: dance 4s infinite cubic-bezier(0.4, 0, 0.2, 1);
  animation-delay: 1s;
}
.shape-4 {
  bottom: 30%; left: 15%; width: 100px; height: 100px;
  background: linear-gradient(135deg, #F59E0B, #EF4444);
  transform: rotate(45deg);
  animation: dance 6s infinite reverse cubic-bezier(0.4, 0, 0.2, 1);
  animation-delay: 2s;
}

.grid-2x2 {
  display: grid;
  grid-template-columns: repeat(2, 1fr);
  gap: 2rem;
  max-width: 1000px;
  margin: 0 auto;
}
.grid-3x2 {
  display: grid;
  grid-template-columns: repeat(3, 1fr);
  gap: 2rem;
  max-width: 1200px;
  margin: 0 auto;
}
.grid-4x1 {
  display: grid;
  grid-template-columns: repeat(4, 1fr);
  gap: 1.5rem;
  max-width: 1200px;
  margin: 0 auto;
}

.card {
  background: white;
  border-radius: 16px;
  padding: 2rem;
  box-shadow: 0 4px 6px -1px rgba(0, 0, 0, 0.05);
  transition: all 0.3s cubic-bezier(0.4, 0, 0.2, 1);
  display: flex;
  flex-direction: column;
  align-items: flex-start;
  border: 1px solid rgba(0,0,0,0.05);
  position: relative;
  overflow: hidden;
}

.card:hover {
  transform: translateY(-8px);
  box-shadow: 0 20px 25px -5px rgba(0, 0, 0, 0.1), 0 10px 10px -5px rgba(0, 0, 0, 0.04);
}

.card-icon {
  font-size: 2.5rem;
  margin-bottom: 1rem;
  display: inline-block;
  transition: transform 0.3s;
}
.card:hover .card-icon {
  transform: scale(1.1);
}

.card h3 {
  font-size: 1.25rem;
  margin-bottom: 0.5rem;
}
.card p {
  color: var(--text-muted);
  line-height: 1.5;
  margin-bottom: 1.5rem;
  flex-grow: 1;
}
.card button {
  margin-top: auto;
  align-self: flex-start;
}

.card-glow:hover {
  box-shadow: 0 0 20px rgba(37, 99, 235, 0.2);
  border-color: rgba(37, 99, 235, 0.3);
}

.card-blue-border {
  border-left: 4px solid var(--primary);
}

.trans-large {
  display: grid;
  grid-template-columns: repeat(2, 1fr);
  gap: 2rem;
  max-width: 1200px;
  margin: 0 auto 2rem;
}
.trans-small {
  display: grid;
  grid-template-columns: repeat(3, 1fr);
  gap: 2rem;
  max-width: 1200px;
  margin: 0 auto;
}

.how-it-works {
  display: flex;
  justify-content: space-between;
  align-items: center;
  max-width: 1000px;
  margin: 0 auto;
  position: relative;
}
.how-step {
  display: flex;
  flex-direction: column;
  align-items: center;
  text-align: center;
  z-index: 2;
  background: var(--bg-white);
  padding: 1rem;
  border-radius: 50%;
  width: 150px;
}
.step-icon {
  width: 80px;
  height: 80px;
  background: var(--bg-gray);
  border-radius: 50%;
  display: flex;
  justify-content: center;
  align-items: center;
  font-size: 2rem;
  color: var(--primary);
  margin-bottom: 1rem;
  box-shadow: 0 4px 6px rgba(0,0,0,0.05);
}
.how-line {
  position: absolute;
  top: 50px;
  left: 10%;
  right: 10%;
  height: 4px;
  background: var(--bg-gray);
  z-index: 1;
}
.how-line-fill {
  height: 100%;
  background: var(--primary);
  width: 0;
  transition: width 1.5s ease-out;
}
.how-line-fill.visible {
  width: 100%;
}

.stats-grid {
  display: grid;
  grid-template-columns: repeat(4, 1fr);
  gap: 2rem;
  max-width: 1200px;
  margin: 0 auto;
  text-align: center;
}
.stat-number {
  font-size: 3rem;
  font-weight: 800;
  font-family: var(--font-heading);
  color: var(--primary);
  margin-bottom: 0.5rem;
}
.stat-label {
  font-weight: 500;
  color: var(--text-muted);
}

.contact-form {
  max-width: 600px;
  margin: 0 auto;
  display: flex;
  flex-direction: column;
  gap: 1rem;
}
.form-input, .form-textarea {
  width: 100%;
  padding: 1rem;
  border: 1px solid #CBD5E1;
  border-radius: 8px;
  font-family: var(--font-body);
  font-size: 1rem;
  box-sizing: border-box;
  transition: border-color 0.2s;
}
.form-input:focus, .form-textarea:focus {
  outline: none;
  border-color: var(--primary);
  box-shadow: 0 0 0 3px rgba(37, 99, 235, 0.1);
}
.form-textarea {
  min-height: 150px;
  resize: vertical;
}

footer {
  text-align: center;
  padding: 2rem;
  background: var(--text-main);
  color: white;
}
.social-links {
  display: flex;
  justify-content: center;
  gap: 1.5rem;
  margin-top: 1rem;
}
.social-links a {
  color: white;
  font-size: 1.5rem;
  text-decoration: none;
  opacity: 0.8;
  transition: opacity 0.2s;
}
.social-links a:hover {
  opacity: 1;
}

.modal-overlay {
  position: fixed;
  top: 0;
  left: 0;
  width: 100%;
  height: 100%;
  background: rgba(15, 23, 42, 0.8);
  backdrop-filter: blur(4px);
  z-index: 2000;
  display: flex;
  justify-content: center;
  align-items: center;
  opacity: 0;
  visibility: hidden;
  transition: all 0.3s ease;
}
.modal-overlay.active {
  opacity: 1;
  visibility: visible;
}
.modal-content {
  background: white;
  width: 90%;
  max-width: 1000px;
  height: 80vh;
  border-radius: 16px;
  position: relative;
  display: flex;
  flex-direction: column;
  overflow: hidden;
  transform: scale(0.95);
  transition: transform 0.3s ease;
}
.modal-overlay.active .modal-content {
  transform: scale(1);
}
.modal-header {
  padding: 1rem 1.5rem;
  border-bottom: 1px solid #E2E8F0;
  display: flex;
  justify-content: space-between;
  align-items: center;
}
.modal-header h3 {
  margin: 0;
  font-size: 1.25rem;
}
.close-btn {
  background: none;
  border: none;
  font-size: 1.5rem;
  cursor: pointer;
  color: var(--text-muted);
  transition: color 0.2s;
}
.close-btn:hover {
  color: var(--text-main);
}
.modal-body {
  flex-grow: 1;
  position: relative;
}
.modal-iframe {
  width: 100%;
  height: 100%;
  border: none;
}
.modal-placeholder {
  position: absolute;
  top: 0;
  left: 0;
  width: 100%;
  height: 100%;
  display: flex;
  flex-direction: column;
  justify-content: center;
  align-items: center;
  background: var(--bg-gray);
  color: var(--text-muted);
}
.modal-placeholder-icon {
  font-size: 4rem;
  margin-bottom: 1rem;
}

@media (max-width: 1024px) {
  .hero h1 { font-size: 3.5rem; }
  .grid-3x2, .grid-4x1 { grid-template-columns: repeat(2, 1fr); }
  .how-it-works { flex-direction: column; gap: 2rem; }
  .how-line { display: none; }
}
@media (max-width: 768px) {
  .nav-links {
    display: none;
    position: absolute;
    top: 100%;
    left: 0;
    width: 100%;
    background: white;
    flex-direction: column;
    padding: 1rem 0;
    box-shadow: 0 4px 6px rgba(0,0,0,0.05);
  }
  .nav-links.active { display: flex; }
  .nav-links a { padding: 0.5rem 5%; }
  .hamburger { display: block; }
  
  .hero h1 { font-size: 2.5rem; }
  .grid-2x2, .trans-large, .trans-small, .grid-3x2, .grid-4x1 { grid-template-columns: 1fr; }
  .stats-grid { grid-template-columns: repeat(2, 1fr); }
}
@media (max-width: 480px) {
  .stats-grid { grid-template-columns: 1fr; }
  .hero-btns { flex-direction: column; width: 100%; }
}
.forge-banner {
  position: fixed;
  top: 100px;
  left: 50%;
  transform: translateX(-50%);
  z-index: 1000;
  font-weight: 800;
  font-size: 1.1rem;
  padding: 0.6rem 2rem;
  border-radius: 50px;
  transition: all 0.5s cubic-bezier(0.175, 0.885, 0.32, 1.275);
  pointer-events: none;
  font-family: var(--font-heading);
}
.forge-banner.plain {
  background: white;
  color: #64748B;
  box-shadow: 0 4px 15px rgba(0,0,0,0.05);
  opacity: 0.8;
  transform: translateX(-50%) scale(0.9);
}
.forge-banner.modern {
  background: linear-gradient(135deg, #2563EB, #8B5CF6);
  color: white;
  box-shadow: 0 10px 30px rgba(37, 99, 235, 0.4);
  transform: translateX(-50%) scale(1.1) translateY(10px);
  letter-spacing: 1px;
  text-transform: uppercase;
  opacity: 1;
}
  `;

  return (
    <>
      <style>{styles}</style>
      <div className="app-container">
        <ForgeBanner direction={scrollDirection} />
        
        {/* Navigation Bar */}
        <nav className={`navbar ${scrolled ? 'scrolled' : ''}`}>
          <a href="#home" className="nav-logo">⚡ AutoTools Pro</a>
          <div className={`nav-links ${menuOpen ? 'active' : ''}`}>
            <a href="#home" onClick={() => setMenuOpen(false)}>Home</a>
            <a href="#tools" onClick={() => setMenuOpen(false)}>Tools</a>
            <a href="#contact" onClick={() => setMenuOpen(false)}>Contact</a>
          </div>
          <button className="hamburger" onClick={() => setMenuOpen(!menuOpen)}>
            ☰
          </button>
        </nav>

        {/* Hero Section */}
        <section id="home" className="hero bg-white">
          <div className="shape shape-1"></div>
          <div className="shape shape-2"></div>
          <div className="shape shape-3"></div>
          <div className="shape shape-4"></div>
          <h1 className="reveal-up">Automate <span className="dancing-text">Everything</span>.<br/>Work Smarter.</h1>
          <p className="reveal-up delay-100">
            Powerful automation tools for docs, translation, Google & Facebook — all in one place.
          </p>
          <div className="hero-btns reveal-up delay-200">
            <a href="#docs" className="btn btn-primary" style={{textDecoration: 'none'}}>Explore Tools</a>
            <button className="btn btn-outline" onClick={() => openModal('Demo Video')}>Watch Demo</button>
          </div>
          <div className="scroll-indicator">↓</div>
        </section>

        {/* Scroll Sequence Video */}
        <ScrollSequence />

        {/* Automation Suite */}
        <section id="tools" className="bg-white">
          <h2 className="section-title reveal-up">Our Automation Suite</h2>
          <div className="grid-2x2">
            <ToolCard 
              icon="🔍" 
              title="Search Scraper" 
              desc="Bulk Google Maps data extraction for business leads." 
              delay="100" 
              onClick={openModal} 
            />
            <ToolCard 
              icon="📊" 
              title="Excel Merger" 
              desc="Combine multiple Excel spreadsheets into one master file." 
              delay="200" 
              onClick={openModal} 
            />
            <ToolCard 
              icon="🌍" 
              title="Google Translator" 
              desc="Bulk Translator. Translate thousands of rows from Excel/CSV in one click." 
              delay="300" 
              onClick={openModal} 
            />
            <ToolCard 
              icon="📱" 
              title="QR Code Generator" 
              desc="Generate high-quality QR codes for any text or URL." 
              delay="400" 
              onClick={openModal} 
            />
          </div>
        </section>

        {/* How It Works */}
        <section id="how-it-works" className="bg-white">
          <h2 className="section-title reveal-up">How It Works</h2>
          <div className="how-it-works">
            <div className="how-line"><div className="how-line-fill"></div></div>
            
            <div className="how-step reveal-up delay-100">
              <div className="step-icon reveal-scale delay-200">1️⃣</div>
              <h3>Choose Your Tool</h3>
            </div>
            <div className="how-step reveal-up delay-300">
              <div className="step-icon reveal-scale delay-400">2️⃣</div>
              <h3>Upload or Configure</h3>
            </div>
            <div className="how-step reveal-up delay-500">
              <div className="step-icon reveal-scale delay-600">3️⃣</div>
              <h3>Download Results</h3>
            </div>
          </div>
        </section>

        {/* Stats Counter */}
        <section id="stats" className="bg-white" style={{paddingTop: '2rem'}}>
          <div className="stats-grid">
            <div className="stat-item reveal-up delay-100">
              <Counter end={10000} duration={2000} suffix="+" />
              <div className="stat-label">Files Processed</div>
            </div>
            <div className="stat-item reveal-up delay-200">
              <Counter end={50} duration={2000} suffix="+" />
              <div className="stat-label">Tools Available</div>
            </div>
            <div className="stat-item reveal-up delay-300">
              <Counter end={100} duration={2000} suffix="+" />
              <div className="stat-label">Languages Supported</div>
            </div>
            <div className="stat-item reveal-up delay-400">
              <Counter end={99.9} duration={2000} suffix="%" isFloat={true} />
              <div className="stat-label">Uptime</div>
            </div>
          </div>
        </section>

        {/* Contact Form */}
        <section id="contact" className="bg-gray">
          <h2 className="section-title reveal-up">Contact Us</h2>
          <form className="contact-form reveal-up delay-200" onSubmit={(e) => e.preventDefault()}>
            <input type="text" className="form-input" placeholder="Your Name" required />
            <input type="email" className="form-input" placeholder="Your Email" required />
            <textarea className="form-textarea" placeholder="Your Message" required></textarea>
            <button type="submit" className="btn btn-primary" style={{alignSelf: 'flex-start'}}>Send Message</button>
          </form>
        </section>

        {/* Footer */}
        <footer>
          <p>&copy; {new Date().getFullYear()} AutoTools Pro. All rights reserved.</p>
          <div className="social-links">
            <a href="#" title="X">𝕏</a>
            <a href="#" title="LinkedIn">in</a>
            <a href="#" title="Facebook">f</a>
          </div>
        </footer>

        {/* Modal */}
        <div className={`modal-overlay ${modalOpen ? 'active' : ''}`} onClick={closeModal}>
          <div className="modal-content" onClick={e => e.stopPropagation()}>
            <div className="modal-header">
              <h3>{currentTool || 'Tool Launcher'}</h3>
              <button className="close-btn" onClick={closeModal}>&times;</button>
            </div>
            <div className="modal-body">
              {currentTool === 'Search Scraper' ? (
                <ScraperForm />
              ) : currentTool === 'Google Translator' ? (
                <TranslatorForm />
              ) : currentTool === 'Excel Merger' ? (
                <ExcelMergerForm />
              ) : currentTool === 'QR Code Generator' ? (
                <QRCodeForm />
              ) : (
                <div className="modal-placeholder">
                  <div className="modal-placeholder-icon">🚧</div>
                  <h2>{currentTool} Launching...</h2>
                  <p>Our team is currently integrating this tool into the web platform. Check back soon!</p>
                </div>
              )}
            </div>
          </div>
        </div>

      </div>
    </>
  );
}
