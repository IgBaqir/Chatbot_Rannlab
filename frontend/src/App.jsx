import React, { useState, useEffect } from 'react';
import ChatWindow from './components/ChatWindow';
import AdminDashboard from './components/AdminDashboard';
import RoleSelection from './components/RoleSelection';
import EmployeeLoginModal from './components/EmployeeLoginModal';
import { v4 as uuidv4 } from 'uuid';
import { getMockToken } from './api';

function App() {
  const [sessionId, setSessionId] = useState(() => {
    const saved = localStorage.getItem('rannlab_session_id');
    if (saved) return saved;
    const newId = uuidv4();
    localStorage.setItem('rannlab_session_id', newId);
    return newId;
  });
  const [userToken, setUserToken] = useState(null);
  const [selectedRole, setSelectedRole] = useState(null);
  const [showEmployeeModal, setShowEmployeeModal] = useState(false);

  const handleSelectRole = (domain) => {
    if (domain === 'employee') {
      setShowEmployeeModal(true);
    } else {
      setSelectedRole(domain);
    }
  };

  const handleEmployeeLogin = async (details) => {
    // In a real app, you'd authenticate, then get a token.
    // Here, we just generate a mock one with the provided details.
    const token = await getMockToken(details); // Assuming getMockToken can take details
    setUserToken(token);
    setSelectedRole('employee');
    setShowEmployeeModal(false);
  };

  const handleBackToRoles = () => {
    setSelectedRole(null);
    setUserToken(null);
    // We don't reset session ID, so history is kept if they re-enter same role
  };

  if (!selectedRole) {
    return (
      <>
        <RoleSelection onSelectRole={handleSelectRole} />
        {showEmployeeModal && (
          <EmployeeLoginModal
            onLogin={handleEmployeeLogin}
            onCancel={() => setShowEmployeeModal(false)}
          />
        )}
      </>
    );
  }

  return (
    <div className="fixed inset-0 flex items-center justify-center p-4 bg-[#F8FAFC] animate-in fade-in duration-300">
      <ChatWindow
        sessionId={sessionId}
        userToken={userToken}
        domain={selectedRole}
        onBack={handleBackToRoles}
      />
    </div>
  );
}

export default App;
