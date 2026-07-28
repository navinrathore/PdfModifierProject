import React, { useState, useEffect } from 'react';
import { motion, AnimatePresence } from 'framer-motion';
import { 
  Send, Upload, Download, RefreshCw, 
  AlertCircle, CheckCircle2, ChevronRight,
  Database, FileText, Settings
} from 'lucide-react';
import { getState, processCommand, uploadFile, exportDocument } from './api';
import './index.css';

const App = () => {
  const [state, setState] = useState(null);
  const [command, setCommand] = useState('');
  const [loading, setLoading] = useState(false);
  const [report, setReport] = useState(null);
  const [error, setError] = useState(null);
  const [toast, setToast] = useState(null);

  const showToast = (message, type = 'success') => {
    setToast({ message, type });
    setTimeout(() => setToast(null), 5000);
  };

  useEffect(() => {
    fetchState();
  }, []);

  const fetchState = async () => {
    try {
      const res = await getState();
      setState(res.data);
    } catch (err) {
      setError("Failed to load system state. Is the backend running?");
    }
  };

  const handleCommand = async (e) => {
    e.preventDefault();
    if (!command.trim()) return;
    setLoading(true);
    setReport(null);
    try {
      const res = await processCommand(command);
      setState(res.data.state);
      setReport(res.data.report);
      setCommand('');
    } catch (err) {
      showToast(err.response?.data?.detail || "Command failed", 'error');
    } finally {
      setLoading(false);
    }
  };

  const handleUpload = async (e) => {
    const file = e.target.files[0];
    if (!file) return;
    setLoading(true);
    try {
      const res = await uploadFile(file);
      setState(res.data);
      showToast(`Successfully uploaded: ${file.name}`);
    } catch (err) {
      showToast(err.response?.data?.detail || "Upload failed", 'error');
    } finally {
      setLoading(false);
      e.target.value = null;
    }
  };

  const handleExport = async () => {
    setLoading(true);
    try {
      const res = await exportDocument();
      const url = window.URL.createObjectURL(new Blob([res.data]));
      const link = document.createElement('a');
      link.href = url;
      link.setAttribute('download', 'exported_output.pdf');
      document.body.appendChild(link);
      link.click();
      link.remove();
      showToast('Document exported successfully!');
    } catch (err) {
      showToast('Failed to export document', 'error');
    } finally {
      setLoading(false);
    }
  };

  if (error && !state) {
    return (
      <div className="flex h-screen items-center justify-center bg-brand-dark text-white p-8">
        <div className="glass-card p-8 rounded-2xl border-red-500/30 flex flex-col items-center">
          <AlertCircle className="w-16 h-16 text-red-500 mb-4" />
          <h1 className="text-24 font-bold mb-2">Backend Offline</h1>
          <p className="opacity-50 mb-6 text-center">{error}</p>
          <button onClick={() => window.location.reload()} className="bg-brand-accent px-6 py-2 rounded-lg font-medium hover:brightness-110 transition">
            Retry Connection
          </button>
        </div>
      </div>
    );
  }

  return (
    <div className="min-h-screen bg-brand-dark text-slate-200 overflow-x-hidden p-6 font-sans relative">
      <AnimatePresence>
        {toast && (
          <motion.div
            initial={{ opacity: 0, y: -50, x: '-50%' }}
            animate={{ opacity: 1, y: 0, x: '-50%' }}
            exit={{ opacity: 0, y: -50, x: '-50%' }}
            className={`fixed top-8 left-1/2 z-50 px-6 py-3 rounded-2xl flex items-center gap-3 shadow-2xl backdrop-blur-md border ${
              toast.type === 'error' 
                ? 'bg-red-500/20 text-red-200 border-red-500/30' 
                : 'bg-emerald-500/20 text-emerald-200 border-emerald-500/30'
            }`}
          >
            {toast.type === 'error' ? <AlertCircle className="w-5 h-5 flex-shrink-0" /> : <CheckCircle2 className="w-5 h-5 flex-shrink-0" />}
            <span className="font-medium text-14">{toast.message}</span>
          </motion.div>
        )}
      </AnimatePresence>

      {/* Background Decorative Elements */}
      <div className="fixed top-0 left-0 w-full h-full pointer-events-none -z-10 overflow-hidden">
        <div className="absolute top-[-10%] left-[-10%] w-[40%] h-[40%] bg-indigo-500/10 blur-[120px] rounded-full" />
        <div className="absolute bottom-[-10%] right-[-10%] w-[50%] h-[50%] bg-purple-500/10 blur-[120px] rounded-full" />
      </div>

      {/* Header */}
      <header className="max-w-7xl mx-auto flex justify-between items-center mb-10">
        <motion.div initial={{ x: -20, opacity: 0 }} animate={{ x: 0, opacity: 1 }} className="flex items-center gap-3">
          <div className="w-10 h-10 bg-indigo-600 rounded-xl flex items-center justify-center shadow-lg shadow-indigo-500/20">
            <Database className="text-white w-6 h-6" />
          </div>
          <div>
            <h1 className="text-20 font-bold tracking-tight">AI PARKING <span className="gradient-text">AGENT</span></h1>
            <p className="text-12 opacity-50 uppercase tracking-widest leading-3 mt-1">Version 2.0 • Active Context</p>
          </div>
        </motion.div>

        <div className="flex items-center gap-4">
          <label className="flex items-center gap-2 glass-card px-4 py-2 rounded-xl cursor-pointer hover:bg-white/5 transition border-white/5 border text-14">
            <Upload className="w-4 h-4 text-indigo-400" />
            Upload New
            <input type="file" className="hidden" onChange={handleUpload} />
          </label>
          <button onClick={handleExport} className="flex items-center gap-2 bg-indigo-600/20 text-indigo-300 px-4 py-2 rounded-xl border border-indigo-500/20 text-14 hover:bg-indigo-600/30 transition">
            <Download className="w-4 h-4" />
            Export Draft
          </button>
        </div>
      </header>

      {/* Main Content */}
      <main className="max-w-7xl mx-auto grid grid-cols-1 lg:grid-cols-2 gap-8 mb-32">
        <ListSection 
          title="Monthly Allotment (Main)" 
          data={state?.main_list || []} 
          icon={<CheckCircle2 className="w-5 h-5 text-emerald-400" />}
          meta={state?.current_date}
        />
        <ListSection 
          title="Waitlist Queue" 
          data={state?.wait_list || []} 
          icon={<RefreshCw className="w-5 h-5 text-indigo-400" />}
        />
      </main>

      {/* Persistent Command Interface */}
      <div className="fixed bottom-8 left-0 w-full px-6 flex justify-center pointer-events-none">
        <motion.div 
          initial={{ y: 100 }} 
          animate={{ y: 0 }}
          className="w-full max-w-2xl pointer-events-auto"
        >
          <form onSubmit={handleCommand} className="glass-card p-3 rounded-2xl flex items-center gap-3 animate-glow border-indigo-500/30">
            <div className="pl-3 opacity-50"><ChevronRight className="w-5 h-5" /></div>
            <input 
              value={command}
              onChange={(e) => setCommand(e.target.value)}
              placeholder="E.g. 'Rotate 3 slots, Flat 25 withdrew...'"
              className="flex-1 bg-transparent border-none outline-none text-15 py-2"
              disabled={loading}
            />
            <button 
              type="submit" 
              className={`p-3 rounded-xl transition ${loading ? 'bg-slate-700 opacity-50 cursor-not-allowed' : 'bg-indigo-600 hover:brightness-110 shadow-lg shadow-indigo-500/20'}`}
              disabled={loading}
            >
              {loading ? <RefreshCw className="w-5 h-5 animate-spin" /> : <Send className="w-5 h-5" />}
            </button>
          </form>
        </motion.div>
      </div>

      {/* Report Summary Drawer/Overlay */}
      <AnimatePresence>
        {report && (
          <motion.div 
            initial={{ opacity: 0, scale: 0.95 }}
            animate={{ opacity: 1, scale: 1 }}
            exit={{ opacity: 0, scale: 0.95 }}
            className="fixed inset-0 z-50 flex items-center justify-center p-6 bg-brand-dark/80 backdrop-blur-sm"
          >
            <div className="glass-card w-full max-w-lg rounded-3xl p-8 border-indigo-500/30 overflow-hidden relative">
               <button onClick={() => setReport(null)} className="absolute top-4 right-4 text-white/30 hover:text-white transition">X</button>
               <h2 className="text-24 font-bold mb-6 flex items-center gap-3">
                 <Settings className="text-indigo-400" /> Operation Summary
               </h2>
               <div className="space-y-4 max-h-[60vh] overflow-y-auto pr-2 custom-scrollbar">
                  <div className="bg-white/5 p-4 rounded-2xl border border-white/5">
                    <p className="text-14 opacity-50 uppercase tracking-widest mb-2">Rollovers Done</p>
                    <p className="text-32 font-bold text-indigo-400">{report.rotations}</p>
                  </div>
                  
                  <ReportList title="Successful Additions" items={report.additions.success} color="text-emerald-400" />
                  <ReportList title="Successful Withdrawals" items={report.withdrawals.success} color="text-red-400" />
                  <ReportList title="Mandated Allocations" items={report.mandated.success} color="text-amber-400" />
                  
                  {report.unsupported_requests && (
                    <div className="bg-red-500/10 p-4 rounded-2xl border border-red-500/20">
                      <p className="text-12 font-bold text-red-400 uppercase tracking-widest mb-2 flex items-center gap-2">
                        <AlertCircle className="w-4 h-4" /> Unsupported Requests
                      </p>
                      <p className="text-14 italic opacity-70">"{report.unsupported_requests}"</p>
                    </div>
                  )}
               </div>
               <button onClick={() => setReport(null)} className="w-full mt-6 bg-indigo-600 py-3 rounded-xl font-bold hover:brightness-110 transition mt-auto">
                 Got it
               </button>
            </div>
          </motion.div>
        )}
      </AnimatePresence>
    </div>
  );
};

const ListSection = ({ title, data, icon, meta }) => (
  <motion.section 
    initial={{ y: 20, opacity: 0 }} 
    animate={{ y: 0, opacity: 1 }}
    className="flex flex-col h-[600px]"
  >
    <div className="flex justify-between items-end mb-4 px-2">
      <div className="flex items-center gap-2">
        {icon}
        <h3 className="text-18 font-semibold opacity-90">{title}</h3>
      </div>
      {meta && <span className="text-12 opacity-40 font-mono tracking-tighter uppercase">{meta}</span>}
    </div>
    <div className="glass-card flex-1 rounded-3xl overflow-hidden flex flex-col border-white/5 shadow-2xl">
      <div className="overflow-y-auto flex-1 custom-scrollbar">
        <table className="w-full text-left border-collapse">
          <thead className="sticky top-0 bg-brand-secondary z-10">
            <tr className="border-b border-white/5">
              {data[0] && Object.keys(data[0]).slice(0, 5).map(k => (
                <th key={k} className="p-4 text-11 uppercase tracking-widest opacity-40 font-bold">{k}</th>
              ))}
            </tr>
          </thead>
          <tbody>
            <AnimatePresence mode='popLayout'>
              {data.map((row, i) => (
                <motion.tr 
                  layout
                  key={row['S. N.'] || i}
                  initial={{ opacity: 0 }}
                  animate={{ opacity: 1 }}
                  exit={{ opacity: 0, scale: 0.95 }}
                  className="border-b border-white/5 hover:bg-white/[0.02] transition"
                >
                  {Object.values(row).slice(0, 5).map((v, j) => (
                    <td key={j} className="p-4 text-14 font-medium opacity-80 whitespace-nowrap">
                      {v || <span className="opacity-20">—</span>}
                    </td>
                  ))}
                </motion.tr>
              ))}
            </AnimatePresence>
          </tbody>
        </table>
        {data.length === 0 && (
          <div className="h-full flex flex-col items-center justify-center opacity-20 p-8 text-center">
            <FileText className="w-16 h-16 mb-4" />
            <p className="text-18">No entries found yet.</p>
            <p className="text-14 italic leading-tight mt-1">Try uploading a circular or parsing a new state.</p>
          </div>
        )}
      </div>
    </div>
  </motion.section>
);

const ReportList = ({ title, items, color }) => {
  if (!items || items.length === 0) return null;
  return (
    <div className="bg-white/5 p-4 rounded-2xl border border-white/5">
      <p className="text-12 opacity-50 uppercase tracking-widest mb-3">{title}</p>
      <div className="flex flex-wrap gap-2">
        {items.map(it => (
          <span key={it} className={`${color} bg-white/5 px-3 py-1 rounded-lg border border-white/5 text-13 font-bold`}>{it}</span>
        ))}
      </div>
    </div>
  );
};

export default App;
