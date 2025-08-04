// Updated src/services/api.js - Add these missing functions
import axios from 'axios';

const API_BASE_URL = 'http://localhost:8000';

// Create axios instance
const apiClient = axios.create({
  baseURL: API_BASE_URL,
  headers: {
    'Content-Type': 'application/json',
  },
});

// Add token to requests
apiClient.interceptors.request.use((config) => {
  const token = localStorage.getItem('token');
  if (token) {
    config.headers.Authorization = `Bearer ${token}`;
  }
  return config;
});

// Handle response errors
apiClient.interceptors.response.use(
  (response) => response,
  (error) => {
    console.error('API Error:', error);
    
    if (error.response?.status === 401) {
      localStorage.removeItem('token');
      localStorage.removeItem('user');
      window.location.href = '/';
    }
    
    // Ensure error has proper structure for frontend
    if (error.code === 'ERR_NETWORK') {
      error.message = 'Cannot connect to server. Please check if the backend is running on http://localhost:8000';
    }
    
    return Promise.reject(error);
  }
);

export const api = {
  // Auth endpoints
  login: async (credentials) => {
    try {
      const formData = new FormData();
      formData.append('username', credentials.username);
      formData.append('password', credentials.password);
      
      const response = await axios.post(`${API_BASE_URL}/auth/login`, formData, {
        headers: {
          'Content-Type': 'application/x-www-form-urlencoded',
        },
      });
      return response.data;
    } catch (error) {
      console.error('Login API error:', error);
      throw error;
    }
  },

  register: async (userData) => {
    try {
      const response = await apiClient.post('/auth/register', userData);
      return response.data;
    } catch (error) {
      console.error('Register API error:', error);
      throw error;
    }
  },

  // Admin endpoints
  getUsers: async () => {
    try {
      const response = await apiClient.get('/admin/users');
      return response.data;
    } catch (error) {
      console.error('Get users API error:', error);
      throw error;
    }
  },

  createUser: async (userData) => {
    try {
      const response = await apiClient.post('/admin/add-user', userData);
      return response.data;
    } catch (error) {
      console.error('Create user API error:', error);
      throw error;
    }
  },

  deleteUser: async (userId) => {
    try {
      const response = await apiClient.delete(`/admin/delete-user/${userId}`);
      return response.data;
    } catch (error) {
      console.error('Delete user API error:', error);
      throw error;
    }
  },

  promoteUser: async (userId) => {
    try {
      const response = await apiClient.patch(`/admin/promote/${userId}`);
      return response.data;
    } catch (error) {
      console.error('Promote user API error:', error);
      throw error;
    }
  },

  generatePayroll: async (userId, month, year) => {
    try {
      const response = await apiClient.post(`/admin/generate-payroll/${userId}`, null, {
        params: { month, year }
      });
      return response.data;
    } catch (error) {
      console.error('Generate payroll API error:', error);
      throw error;
    }
  },

  getPayrollReport: async (month, year) => {
    try {
      const response = await apiClient.get('/admin/payroll-report', {
        params: { month, year }
      });
      return response.data;
    } catch (error) {
      console.error('Get payroll report API error:', error);
      throw error;
    }
  },

  exportPayrollCSV: async (month, year) => {
    try {
      const response = await apiClient.get('/admin/payroll-export-csv', {
        params: { month, year },
        responseType: 'blob'
      });
      return response.data;
    } catch (error) {
      console.error('Export payroll CSV API error:', error);
      throw error;
    }
  },

  getDashboardSummary: async () => {
    try {
      const response = await apiClient.get('/admin/dashboard-summary');
      return response.data;
    } catch (error) {
      console.error('Get dashboard summary API error:', error);
      // Return default data if API fails
      return {
        total_employees: 0,
        approved_loans: 0,
        approved_leaves: 0,
        monthly_payroll: 0
      };
    }
  },

  // Manager endpoints
  getEmployees: async () => {
    try {
      const response = await apiClient.get('/manager/employees');
      return response.data;
    } catch (error) {
      console.error('Get employees API error:', error);
      // Return empty array if API fails
      return [];
    }
  },

  getEmployeeAttendance: async (employeeId) => {
    try {
      const response = await apiClient.get(`/manager/attendance/${employeeId}`);
      return response.data;
    } catch (error) {
      console.error('Get employee attendance API error:', error);
      throw error;
    }
  },

  getLeaveRequests: async () => {
    try {
      const response = await apiClient.get('/manager/leave-requests');
      return response.data;
    } catch (error) {
      console.error('Get leave requests API error:', error);
      // Return empty array if API fails
      return [];
    }
  },

  approveLeave: async (leaveId, decision) => {
    try {
      const response = await apiClient.patch(`/manager/approve-leave/${leaveId}`, null, {
        params: { decision }
      });
      return response.data;
    } catch (error) {
      console.error('Approve leave API error:', error);
      throw error;
    }
  },

  getLoanRequests: async () => {
    try {
      const response = await apiClient.get('/manager/loan-requests');
      return response.data;
    } catch (error) {
      console.error('Get loan requests API error:', error);
      // Return empty array if API fails
      return [];
    }
  },

  approveLoan: async (loanId, decision) => {
    try {
      const response = await apiClient.patch(`/manager/approve-loan/${loanId}`, null, {
        params: { decision }
      });
      return response.data;
    } catch (error) {
      console.error('Approve loan API error:', error);
      throw error;
    }
  },

  // Employee endpoints
  getProfile: async () => {
    try {
      const response = await apiClient.get('/employee/me');
      return response.data;
    } catch (error) {
      console.error('Get profile API error:', error);
      throw error;
    }
  },

  applyLeave: async (leaveData) => {
    try {
      const response = await apiClient.post('/employee/apply-leave', leaveData);
      return response.data;
    } catch (error) {
      console.error('Apply leave API error:', error);
      throw error;
    }
  },

  applyLoan: async (loanData) => {
    try {
      const response = await apiClient.post('/employee/apply-loan', loanData);
      return response.data;
    } catch (error) {
      console.error('Apply loan API error:', error);
      throw error;
    }
  },

  markAttendance: async (timeIn) => {
    try {
      const response = await apiClient.post('/employee/mark-attendance', {
        time_in: timeIn
      });
      return response.data;
    } catch (error) {
      console.error('Mark attendance API error:', error);
      throw error;
    }
  },
};