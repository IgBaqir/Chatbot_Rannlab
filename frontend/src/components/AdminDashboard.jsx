import React, { useState, useEffect } from 'react';
import { getAllTickets, getAllCandidates, getAllSessions, getAiInterest, updateTicket } from '../api';

const TicketCard = ({ ticket, adminToken, onUpdate }) => {
  const [isEditing, setIsEditing] = useState(false);
  const [status, setStatus] = useState(ticket.status || 'Open');
  const [resolution, setResolution] = useState(ticket.resolution || '');
  const [assignedTo, setAssignedTo] = useState(ticket.assigned_to || '');
  const [saving, setSaving] = useState(false);

  useEffect(() => {
    setStatus(ticket.status || 'Open');
    setResolution(ticket.resolution || '');
    setAssignedTo(ticket.assigned_to || '');
  }, [ticket.id, ticket.status, ticket.resolution, ticket.assigned_to]);

  const handleSave = async () => {
    setSaving(true);
    try {
      await updateTicket(ticket.id, { status, resolution: resolution || undefined, assigned_to: assignedTo || undefined }, adminToken);
      setIsEditing(false);
      onUpdate();
    } catch (e) {
      console.error(e);
    } finally {
      setSaving(false);
    }
  };

  const statusColors = { Open: 'bg-gray-100 text-gray-700', 'In Progress': 'bg-blue-100 text-blue-700', Resolved: 'bg-green-100 text-green-700', Closed: 'bg-slate-100 text-slate-600' };
  return (
    <div className="bg-white p-5 rounded-xl border border-gray-200 shadow-sm hover:shadow-md transition-shadow">
      <div className="flex justify-between items-start mb-3">
        <span className="text-xs font-black text-gray-400 uppercase tracking-widest">Ticket #{ticket.id}</span>
        <div className="flex gap-2">
          <span className={`px-2 py-0.5 rounded text-[10px] font-bold uppercase ${
            ticket.severity === 'P0' ? 'bg-red-100 text-red-700' :
            ticket.severity === 'P1' ? 'bg-orange-100 text-orange-700' : 'bg-blue-100 text-blue-700'
          }`}>{ticket.severity}</span>
          <span className={`px-2 py-0.5 rounded text-[10px] font-bold ${statusColors[ticket.status] || statusColors.Open}`}>{ticket.status}</span>
        </div>
      </div>
      <p className="text-gray-800 font-medium mb-2">{ticket.issue_summary}</p>
      {ticket.error_details && (() => {
        const details = typeof ticket.error_details === 'string' ? (() => { try { return JSON.parse(ticket.error_details); } catch { return null; } })() : ticket.error_details;
        return details && (
        <div className="text-xs text-gray-600 mb-3 bg-gray-50 rounded p-2">
          <span className="font-bold">Problem details:</span>{' '}
          {details.product && `Product: ${details.product}`}
          {details.error_code && ` · Error: ${details.error_code}`}
          {details.issue_type && ` · Type: ${details.issue_type}`}
        </div>
        );
      })()}
      {ticket.resolution && (
        <div className="text-sm text-green-800 bg-green-50 rounded p-2 mb-3">
          <span className="font-bold">Resolution:</span> {ticket.resolution}
        </div>
      )}
      <div className="flex items-center text-[11px] text-gray-500 space-x-4 mb-3">
        <span>Session: {ticket.session_id?.substring(0, 8)}...</span>
        <span>Assigned: {ticket.assigned_to || '—'}</span>
        <span>Created: {ticket.created_at ? new Date(ticket.created_at).toLocaleString() : '—'}</span>
        {ticket.updated_at && <span>Updated: {new Date(ticket.updated_at).toLocaleString()}</span>}
      </div>
      {isEditing ? (
        <div className="border-t pt-3 space-y-2">
          <div>
            <label className="block text-xs font-bold text-gray-600 mb-1">Status</label>
            <select value={status} onChange={(e) => setStatus(e.target.value)} className="w-full p-2 border rounded text-sm">
              <option>Open</option>
              <option>In Progress</option>
              <option>Resolved</option>
              <option>Closed</option>
            </select>
          </div>
          <div>
            <label className="block text-xs font-bold text-gray-600 mb-1">Resolution</label>
            <textarea value={resolution} onChange={(e) => setResolution(e.target.value)} placeholder="How was this resolved?" rows={3} className="w-full p-2 border rounded text-sm" />
          </div>
          <div>
            <label className="block text-xs font-bold text-gray-600 mb-1">Assigned to</label>
            <input type="text" value={assignedTo} onChange={(e) => setAssignedTo(e.target.value)} placeholder="Engineer or team" className="w-full p-2 border rounded text-sm" />
          </div>
          <div className="flex gap-2">
            <button onClick={handleSave} disabled={saving} className="px-4 py-2 bg-[#1A56DB] text-white rounded-lg text-sm font-bold disabled:opacity-50">Save</button>
            <button onClick={() => setIsEditing(false)} className="px-4 py-2 bg-gray-200 text-gray-700 rounded-lg text-sm font-bold">Cancel</button>
          </div>
        </div>
      ) : (
        <button onClick={() => setIsEditing(true)} className="text-sm font-bold text-[#1A56DB] hover:underline">Update status / Add resolution</button>
      )}
    </div>
  );
};

const AdminDashboard = ({ onBack, adminToken, onAuthError }) => {
  const [tickets, setTickets] = useState([]);
  const [candidates, setCandidates] = useState([]);
  const [sessions, setSessions] = useState([]);
  const [aiInterest, setAiInterest] = useState([]);
  const [activeTab, setActiveTab] = useState('sessions');
  const [isLoading, setIsLoading] = useState(true);

  const fetchData = async () => {
    if (!adminToken) return;
    setIsLoading(true);
    try {
      const [t, c, s, ai] = await Promise.all([
        getAllTickets(adminToken),
        getAllCandidates(adminToken),
        getAllSessions(adminToken),
        getAiInterest(adminToken),
      ]);
      setTickets(t);
      setCandidates(c);
      setSessions(s);
      setAiInterest(ai);
    } catch (e) {
      console.error(e);
      if (e?.response?.status === 401) onAuthError?.(); // Token expired, show login again
    } finally {
      setIsLoading(false);
    }
  };

  useEffect(() => {
    fetchData();
  }, []);

  return (
    <div className="flex-1 flex flex-col overflow-hidden bg-gray-50">
      <div className="p-6 border-b bg-white flex justify-between items-center">
        <div className="flex items-center gap-4">
          {onBack && (
            <button
              onClick={onBack}
              className="p-2 rounded-lg hover:bg-gray-100 text-gray-600"
              title="Back"
            >
              ←
            </button>
          )}
          <h2 className="text-xl font-bold text-gray-800">Admin Database Viewer</h2>
        </div>
        <div className="flex space-x-2">
          <button
            onClick={() => setActiveTab('sessions')}
            className={`px-4 py-2 rounded-lg text-sm font-bold transition-all ${
              activeTab === 'sessions' ? 'bg-[#1A56DB] text-white' : 'bg-gray-100 text-gray-600 hover:bg-gray-200'
            }`}
          >
            Sessions ({sessions.length})
          </button>
          <button
            onClick={() => setActiveTab('ai-interest')}
            className={`px-4 py-2 rounded-lg text-sm font-bold transition-all ${
              activeTab === 'ai-interest' ? 'bg-amber-500 text-white' : 'bg-amber-100 text-amber-800 hover:bg-amber-200'
            }`}
            title="AI-related service queries (hot topics)"
          >
            🔥 AI Interest ({aiInterest.length})
          </button>
          <button
            onClick={() => setActiveTab('tickets')}
            className={`px-4 py-2 rounded-lg text-sm font-bold transition-all ${
              activeTab === 'tickets' ? 'bg-[#1A56DB] text-white' : 'bg-gray-100 text-gray-600 hover:bg-gray-200'
            }`}
          >
            Support Tickets ({tickets.length})
          </button>
          <button
            onClick={() => setActiveTab('candidates')}
            className={`px-4 py-2 rounded-lg text-sm font-bold transition-all ${
              activeTab === 'candidates' ? 'bg-[#1A56DB] text-white' : 'bg-gray-100 text-gray-600 hover:bg-gray-200'
            }`}
          >
            Candidates ({candidates.length})
          </button>
          <button
            onClick={fetchData}
            className="px-4 py-2 rounded-lg text-sm font-bold bg-gray-200 text-gray-700 hover:bg-gray-300"
          >
            ↻ Refresh
          </button>
        </div>
      </div>

      <div className="flex-1 overflow-y-auto p-6">
        {isLoading ? (
          <div className="flex justify-center items-center h-64 text-gray-400">Loading data...</div>
        ) : activeTab === 'sessions' ? (
          <div className="space-y-4">
            {sessions.length === 0 ? (
              <div className="text-center p-12 bg-white rounded-xl border border-dashed border-gray-300 text-gray-400 italic">No sessions found.</div>
            ) : (
              sessions.map((session) => {
                const hasEmployee = !!session.employee_name;
                const hasCareer = (session.domains || []).includes('CAREER') || (session.candidates?.length > 0);
                return (
                <div key={session.session_id} className={`bg-white p-5 rounded-xl border shadow-sm hover:shadow-md transition-shadow ${session.ai_interest_count > 0 ? 'border-amber-400 border-2' : 'border-gray-200'}`}>
                  <div className="flex justify-between items-start mb-4">
                    <div>
                      <div className="flex items-center gap-2">
                        <p className="text-[10px] text-gray-400 uppercase font-bold tracking-tight">Session ID</p>
                        {session.ai_interest_count > 0 && (
                          <span className="px-2 py-0.5 rounded bg-amber-100 text-amber-800 text-[10px] font-bold">🔥 AI Interest</span>
                        )}
                      </div>
                      <p className="text-gray-800 font-mono text-sm break-all">{session.session_id}</p>
                    </div>
                    <div className="text-right text-xs text-gray-500">
                      Last activity: {session.last_activity ? new Date(session.last_activity).toLocaleString() : '—'}
                    </div>
                  </div>

                  {/* Separate activity sections - Employee vs Career are different flows */}
                  <div className="space-y-3 mb-4">
                    {hasEmployee && (
                      <div className="border-l-4 border-green-500 bg-green-50 rounded-r-lg p-3">
                        <p className="text-[10px] text-green-700 uppercase font-bold tracking-tight">👤 Employee Portal Activity</p>
                        <p className="text-sm font-semibold text-gray-800">
                          {session.employee_name}
                          {session.employee_department && ` (${session.employee_department})`}
                          {session.employee_id && ` · ID: ${session.employee_id}`}
                        </p>
                      </div>
                    )}
                    {hasCareer && (
                      <div className="border-l-4 border-purple-500 bg-purple-50 rounded-r-lg p-3">
                        <p className="text-[10px] text-purple-700 uppercase font-bold tracking-tight">💼 Career Application Activity</p>
                        <div className="flex flex-wrap gap-2 mt-1">
                          {session.cv_filename && (
                            <span className="text-sm text-gray-700">CV: {session.cv_filename}</span>
                          )}
                          {session.candidates?.length > 0 && (
                            <span className="text-sm font-semibold text-purple-800">
                              Candidate: {session.candidates.map(c => `${c.role} (${c.score}/100)`).join(', ')}
                            </span>
                          )}
                        </div>
                      </div>
                    )}
                    {session.ai_interest_count > 0 && (
                      <div className="border-l-4 border-amber-500 bg-amber-50 rounded-r-lg p-3">
                        <p className="text-[10px] text-amber-700 uppercase font-bold tracking-tight">🔥 AI Service Queries (Hot Topic)</p>
                        <ul className="mt-1 space-y-1 text-sm text-gray-700">
                          {session.ai_queries?.slice(0, 3).map((q, i) => (
                            <li key={i} className="truncate">"{q.query}"{q.created_at && ` · ${new Date(q.created_at).toLocaleString()}`}</li>
                          ))}
                          {session.ai_queries?.length > 3 && (
                            <li className="text-amber-700 font-semibold">+{session.ai_queries.length - 3} more</li>
                          )}
                        </ul>
                      </div>
                    )}
                  </div>

                  <div className="grid grid-cols-2 md:grid-cols-3 gap-4">
                    <div className="bg-gray-50 rounded-lg p-3">
                      <p className="text-[10px] text-gray-500 uppercase font-bold">Conversations</p>
                      <p className="text-lg font-black text-gray-800">{session.conversations?.length || 0}</p>
                    </div>
                    <div className="bg-gray-50 rounded-lg p-3">
                      <p className="text-[10px] text-gray-500 uppercase font-bold">Messages</p>
                      <p className="text-lg font-black text-gray-800">{session.message_count || 0}</p>
                    </div>
                    <div className="bg-gray-50 rounded-lg p-3">
                      <p className="text-[10px] text-gray-500 uppercase font-bold">Domains Used</p>
                      <p className="text-sm font-semibold text-gray-800">{session.domains?.join(', ') || '—'}</p>
                    </div>
                  </div>
                  {session.tickets?.length > 0 && (
                    <div className="mt-3 flex flex-wrap gap-2">
                      <span className="px-2 py-1 rounded bg-orange-100 text-orange-700 text-xs font-bold">
                        {session.tickets.length} Support Ticket(s)
                      </span>
                    </div>
                  )}
                </div>
                );
              })
            )}
          </div>
        ) : activeTab === 'ai-interest' ? (
          <div className="space-y-4">
            <div className="bg-amber-50 border border-amber-200 rounded-xl p-4 mb-6">
              <h3 className="font-bold text-amber-900">🔥 AI Interest / Hot Topics</h3>
              <p className="text-sm text-amber-800 mt-1">Queries where users asked about AI, ML, automation, LLM, ChatGPT, etc. These are high-priority leads for AI demo bookings.</p>
            </div>
            {aiInterest.length === 0 ? (
              <div className="text-center p-12 bg-white rounded-xl border border-dashed border-gray-300 text-gray-400 italic">No AI-related queries yet.</div>
            ) : (
              aiInterest.map((item, idx) => (
                <div key={idx} className="bg-white p-5 rounded-xl border-2 border-amber-200 shadow-sm hover:shadow-md transition-shadow">
                  <div className="flex justify-between items-start">
                    <div className="flex-1">
                      <p className="text-sm font-semibold text-gray-800 mb-1">"{item.query}"</p>
                      <p className="text-xs text-gray-500 font-mono">Session: {item.session_id}</p>
                    </div>
                    <span className="px-2 py-1 rounded bg-amber-100 text-amber-800 text-xs font-bold">
                      {item.created_at ? new Date(item.created_at).toLocaleString() : '—'}
                    </span>
                  </div>
                </div>
              ))
            )}
          </div>
        ) : activeTab === 'tickets' ? (
          <div className="space-y-4">
            {tickets.length === 0 ? (
              <div className="text-center p-12 bg-white rounded-xl border border-dashed border-gray-300 text-gray-400 italic">No tickets found in database.</div>
            ) : (
              tickets.map((ticket) => (
                <TicketCard key={ticket.id} ticket={ticket} adminToken={adminToken} onUpdate={fetchData} />
              ))
            )}
          </div>
        ) : (
          <div className="space-y-4">
            {candidates.length === 0 ? (
              <div className="text-center p-12 bg-white rounded-xl border border-dashed border-gray-300 text-gray-400 italic">No candidates found in database.</div>
            ) : (
              candidates.map((candidate) => (
                <div key={candidate.id} className="bg-white p-5 rounded-xl border border-gray-200 shadow-sm hover:shadow-md transition-shadow">
                  <div className="flex justify-between items-start mb-3">
                    <span className="text-xs font-black text-gray-400 uppercase tracking-widest">Candidate ID: {candidate.id}</span>
                    <span className="px-2 py-0.5 rounded text-[10px] font-bold uppercase bg-purple-100 text-purple-700">
                      Score: {candidate.score}/100
                    </span>
                  </div>
                  <div className="grid grid-cols-2 gap-4 mb-4">
                    <div>
                      <p className="text-[10px] text-gray-400 uppercase font-bold tracking-tight">Role Matched</p>
                      <p className="text-gray-800 font-black">{candidate.classified_role}</p>
                    </div>
                    <div>
                      <p className="text-[10px] text-gray-400 uppercase font-bold tracking-tight">Department</p>
                      <p className="text-gray-800 font-black">{candidate.classified_dept || 'General'}</p>
                    </div>
                  </div>
                  <div className="flex items-center text-[11px] text-gray-500 space-x-4 border-t pt-3">
                    <span>Session: {candidate.session_id.substring(0, 8)}...</span>
                    <span>Applied: {new Date(candidate.created_at).toLocaleString()}</span>
                  </div>
                </div>
              ))
            )}
          </div>
        )}
      </div>
    </div>
  );
};

export default AdminDashboard;
