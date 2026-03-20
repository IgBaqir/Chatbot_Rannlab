import React from 'react';

const RoleCard = ({ icon, title, subtitle, color, onClick }) => (
  <div
    onClick={onClick}
    className="bg-white rounded-2xl p-8 border-l-4 transition-all duration-200 ease-in-out shadow-md hover:shadow-xl hover:-translate-y-1 cursor-pointer"
    style={{ borderColor: color }}
  >
    <div className="text-5xl mb-4">{icon}</div>
    <h3 className="text-xl font-bold text-gray-800 mb-1">{title}</h3>
    <p className="text-sm text-gray-500">{subtitle}</p>
  </div>
);

const RoleSelection = ({ onSelectRole, onShowAdmin, onStartNewSession }) => {
  const roles = [
    {
      icon: '🛍️',
      title: 'Explore Services',
      subtitle: "Learn about Rannlab's products, pricing and AI solutions",
      domain: 'services',
      color: '#1A56DB',
    },
    {
      icon: '💼',
      title: 'Join Rannlab',
      subtitle: 'Apply for a role, upload your CV and take an AI interview',
      domain: 'career',
      color: '#7C3AED',
    },
    {
      icon: '🎧',
      title: 'Customer Support',
      subtitle: 'Already a customer? Report an issue or get help',
      domain: 'customer_issue',
      color: '#DC2626',
    },
    {
      icon: '👤',
      title: 'Employee Portal',
      subtitle: 'Internal team member? Ask HR, BD or Engineering questions',
      domain: 'employee',
      color: '#059669',
    },
  ];

  return (
    <div className="min-h-screen w-full bg-[#F8FAFC] flex items-center justify-center p-4 animate-in fade-in duration-500 relative">
      <div className="absolute top-6 right-6 flex gap-2">
        {onStartNewSession && (
          <button
            onClick={onStartNewSession}
            className="px-4 py-2 rounded-lg bg-[#1A56DB] hover:bg-blue-700 text-white text-sm font-bold"
          >
            🆕 Start new session
          </button>
        )}
        {onShowAdmin && (
          <button
            onClick={onShowAdmin}
            className="px-4 py-2 rounded-lg bg-gray-200 hover:bg-gray-300 text-gray-700 text-sm font-bold"
          >
            ⚙️ Admin Dashboard
          </button>
        )}
      </div>
      <div className="max-w-4xl w-full">
        <div className="text-center mb-12">
          <h1 className="text-4xl font-bold text-gray-800 tracking-tight">Rannlab</h1>
          <p className="text-lg text-gray-500 mt-2">Your Intelligent Business Assistant</p>
        </div>
        <div className="grid grid-cols-1 md:grid-cols-2 gap-8">
          {roles.map((role) => (
            <RoleCard key={role.domain} {...role} onClick={() => onSelectRole(role.domain)} />
          ))}
        </div>
      </div>
    </div>
  );
};

export default RoleSelection;
