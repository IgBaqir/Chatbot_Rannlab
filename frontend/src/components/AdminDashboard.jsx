import React, { useState, useEffect } from 'react';
import { getAllTickets, getAllCandidates } from '../api';

const AdminDashboard = () => {
  const [tickets, setTickets] = useState([]);
  const [candidates, setCandidates] = useState([]);
  const [activeTab, setActiveTab] = useState('tickets');
  const [isLoading, setIsLoading] = useState(true);

  useEffect(() => {
    const fetchData = async () => {
      setIsLoading(true);
      const [t, c] = await Promise.all([getAllTickets(), getAllCandidates()]);
      setTickets(t);
      setCandidates(c);
      setIsLoading(false);
    };
    fetchData();
  }, []);

  return (
    <div className="flex-1 flex flex-col overflow-hidden bg-gray-50">
      <div className="p-6 border-b bg-white flex justify-between items-center">
        <h2 className="text-xl font-bold text-gray-800">Admin Database Viewer</h2>
        <div className="flex space-x-2">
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
        </div>
      </div>

      <div className="flex-1 overflow-y-auto p-6">
        {isLoading ? (
          <div className="flex justify-center items-center h-64 text-gray-400">Loading data...</div>
        ) : activeTab === 'tickets' ? (
          <div className="space-y-4">
            {tickets.length === 0 ? (
              <div className="text-center p-12 bg-white rounded-xl border border-dashed border-gray-300 text-gray-400 italic">No tickets found in database.</div>
            ) : (
              tickets.map((ticket) => (
                <div key={ticket.id} className="bg-white p-5 rounded-xl border border-gray-200 shadow-sm hover:shadow-md transition-shadow">
                  <div className="flex justify-between items-start mb-3">
                    <span className="text-xs font-black text-gray-400 uppercase tracking-widest">Ticket #{ticket.id}</span>
                    <span className={`px-2 py-0.5 rounded text-[10px] font-bold uppercase ${
                      ticket.severity === 'P0' ? 'bg-red-100 text-red-700' :
                      ticket.severity === 'P1' ? 'bg-orange-100 text-orange-700' : 'bg-blue-100 text-blue-700'
                    }`}>
                      {ticket.severity}
                    </span>
                  </div>
                  <p className="text-gray-800 font-medium mb-3">{ticket.issue_summary}</p>
                  <div className="flex items-center text-[11px] text-gray-500 space-x-4">
                    <span>Status: <b className="text-green-600">{ticket.status}</b></span>
                    <span>Session: {ticket.session_id.substring(0, 8)}...</span>
                    <span>Created: {new Date(ticket.created_at).toLocaleString()}</span>
                  </div>
                </div>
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
