import React, { useState } from 'react';

const EmployeeLoginModal = ({ onLogin, onCancel }) => {
  const [email, setEmail] = useState('');
  const [department, setDepartment] = useState('HR');

  const handleSubmit = (e) => {
    e.preventDefault();
    if (!email) return;
    onLogin({ email, department });
  };

  return (
    <div className="fixed inset-0 bg-black/50 flex items-center justify-center p-4 animate-in fade-in duration-200 z-50">
      <div className="bg-white rounded-2xl p-8 shadow-2xl w-full max-w-md animate-in zoom-in-95 duration-300">
        <h2 className="text-2xl font-bold text-gray-800 mb-2">Employee Portal Access</h2>
        <p className="text-gray-500 mb-6">Please enter your details to continue.</p>
        <form onSubmit={handleSubmit}>
          <div className="space-y-4">
            <div>
              <label htmlFor="email" className="block text-sm font-medium text-gray-600 mb-1">Employee Email</label>
              <input
                id="email"
                type="email"
                value={email}
                onChange={(e) => setEmail(e.target.value)}
                placeholder="e.g., alex.smith@rannlab.com"
                className="w-full p-3 border border-gray-200 rounded-xl focus:outline-none focus:ring-2 focus:ring-[#059669] bg-gray-50"
                required
              />
            </div>
            <div>
              <label htmlFor="department" className="block text-sm font-medium text-gray-600 mb-1">Department</label>
              <select
                id="department"
                value={department}
                onChange={(e) => setDepartment(e.target.value)}
                className="w-full p-3 border border-gray-200 rounded-xl focus:outline-none focus:ring-2 focus:ring-[#059669] bg-gray-50 appearance-none"
              >
                <option>HR</option>
                <option>Business Development</option>
                <option>Engineering</option>
                <option>Product</option>
                <option>Finance</option>
              </select>
            </div>
          </div>
          <div className="flex justify-end space-x-3 mt-8">
            <button
              type="button"
              onClick={onCancel}
              className="px-6 py-3 rounded-xl text-sm font-bold text-gray-600 bg-gray-100 hover:bg-gray-200 transition-all"
            >
              Cancel
            </button>
            <button
              type="submit"
              className="px-6 py-3 rounded-xl text-sm font-bold text-white bg-[#059669] hover:bg-green-700 transition-all"
            >
              Login
            </button>
          </div>
        </form>
      </div>
    </div>
  );
};

export default EmployeeLoginModal;
