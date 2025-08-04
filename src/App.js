import React, { useState } from 'react';
import { AppProvider, useAppContext } from './context/AppContext';
import ErrorBoundary from './components/ErrorBoundary';
import LoginPage from './components/LoginPage';
import Sidebar from './components/Sidebar';
import AdminDashboard from './components/AdminDashboard';
import ManagerDashboard from './components/ManagerDashboard';
import EmployeeDashboard from './components/EmployeeDashboard';
import Profile from './components/Profile';
import UserManagement from './components/UserManagement';
import AttendanceForm from './components/AttendanceForm';
import LeaveApplication from './components/LeaveApplication';
import LoanApplication from './components/LoanApplication';

const AppContent = () => {
  const { user, loading, error } = useAppContext();
  const [activeTab, setActiveTab] = useState('dashboard');

  if (loading) {
    return (
      <div className="min-h-screen bg-gray-50 flex items-center justify-center">
        <div className="text-center">
          <div className="animate-spin rounded-full h-12 w-12 border-b-2 border-indigo-600 mx-auto mb-4"></div>
          <p className="text-gray-600">Loading...</p>
        </div>
      </div>
    );
  }

  // Show network error if present
  if (error && !user) {
    return (
      <div className="min-h-screen bg-gray-50 flex items-center justify-center p-4">
        <div className="max-w-md w-full bg-white rounded-xl shadow-lg p-8 text-center">
          <div className="w-16 h-16 bg-red-100 rounded-full flex items-center justify-center mx-auto mb-4">
            <svg className="w-8 h-8 text-red-600" fill="none" stroke="currentColor" viewBox="0 0 24 24">
              <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M12 8v4m0 4h.01M21 12a9 9 0 11-18 0 9 9 0 0118 0z" />
            </svg>
          </div>
          <h2 className="text-xl font-bold text-gray-900 mb-2">Connection Error</h2>
          <p className="text-gray-600 mb-6">{error}</p>
          <button 
            onClick={() => window.location.reload()}
            className="bg-indigo-600 text-white px-6 py-2 rounded-lg hover:bg-indigo-700"
          >
            Try Again
          </button>
        </div>
      </div>
    );
  }

  if (!user) {
    return <LoginPage />;
  }

  const renderContent = () => {
    try {
      switch (activeTab) {
        case 'dashboard':
          if (user.role === 'admin') return <AdminDashboard />;
          if (user.role === 'manager') return <ManagerDashboard />;
          return <EmployeeDashboard setActiveTab={setActiveTab} />;
        case 'profile':
          return <Profile />;
        case 'users':
          return user.role === 'admin' ? <UserManagement /> : <div>Access Denied</div>;
        case 'attendance':
          return user.role === 'employee' ? <AttendanceForm /> : <div>Access Denied</div>;
        case 'leave':
          return user.role === 'employee' ? <LeaveApplication /> : <div>Access Denied</div>;
        case 'loan':
          return user.role === 'employee' ? <LoanApplication /> : <div>Access Denied</div>;
        case 'leave-requests':
          return user.role === 'manager' ? <div>Leave Requests (Coming Soon)</div> : <div>Access Denied</div>;
        case 'loan-requests':
          return user.role === 'manager' ? <div>Loan Requests (Coming Soon)</div> : <div>Access Denied</div>;
        case 'employees':
          return user.role === 'manager' ? <div>Employees (Coming Soon)</div> : <div>Access Denied</div>;
        case 'payroll':
          return user.role === 'admin' ? <div>Payroll Management (Coming Soon)</div> : <div>Access Denied</div>;
        case 'reports':
          return user.role === 'admin' ? <div>Reports (Coming Soon)</div> : <div>Access Denied</div>;
        default:
          return <div className="text-center py-8 text-gray-500">Page not found</div>;
      }
    } catch (error) {
      console.error('Error rendering content:', error);
      return (
        <div className="text-center py-8">
          <p className="text-red-600">Error loading page content</p>
          <button 
            onClick={() => setActiveTab('dashboard')}
            className="mt-4 bg-indigo-600 text-white px-4 py-2 rounded"
          >
            Go to Dashboard
          </button>
        </div>
      );
    }
  };

  return (
    <div className="flex h-screen bg-gray-50">
      <Sidebar activeTab={activeTab} setActiveTab={setActiveTab} />
      <div className="flex-1 overflow-auto">
        <main className="p-8">
          <ErrorBoundary>
            {renderContent()}
          </ErrorBoundary>
        </main>
      </div>
    </div>
  );
};

function App() {
  return (
    <ErrorBoundary>
      <AppProvider>
        <AppContent />
      </AppProvider>
    </ErrorBoundary>
  );
}

export default App;