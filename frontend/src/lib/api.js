import axios from "axios";
import Cookies from "js-cookie";

const API_URL = process.env.NEXT_PUBLIC_API_URL || "/api/v1";

const api = axios.create({ baseURL: API_URL });

api.interceptors.request.use((config) => {
  const token = Cookies.get("access_token");
  if (token) config.headers.Authorization = `Bearer ${token}`;
  return config;
});

api.interceptors.response.use(
  (res) => res,
  async (error) => {
    const original = error.config;
    if (error.response?.status === 401 && !original._retry) {
      original._retry = true;
      const refresh = Cookies.get("refresh_token");
      if (refresh) {
        try {
          const { data } = await axios.post(`${API_URL}/auth/refresh`, { refresh_token: refresh });
          Cookies.set("access_token", data.access_token, { expires: 1 / 48 });
          Cookies.set("refresh_token", data.refresh_token, { expires: 7 });
          original.headers.Authorization = `Bearer ${data.access_token}`;
          return api(original);
        } catch {
          Cookies.remove("access_token");
          Cookies.remove("refresh_token");
          Cookies.remove("user");
          window.location.href = "/login";
        }
      }
    }
    return Promise.reject(error);
  }
);

export const authApi = {
  login: (email, password) => api.post("/auth/login", { email, password }),
  me: () => api.get("/auth/me"),
};

export const sisApi = {
  getStudents: (params) => api.get("/sis/students", { params }),
  getStudent: (id) => api.get(`/sis/students/${id}`),
  getStats: () => api.get("/sis/stats"),
  getInstitutions: () => api.get("/sis/institutions"),
  createStudent: (data) => api.post("/sis/students", data),
  updateStudent: (id, data) => api.put(`/sis/students/${id}`, data),
  updateJourneyStage: (studentId, stageNumber, data) =>
    api.put(`/sis/students/${studentId}/journey/${stageNumber}`, data),
};

export const lmsApi = {
  getProgrammes: (params) => api.get("/lms/programmes", { params }),
  getProgrammeCourses: (progId) => api.get(`/lms/programmes/${progId}/courses`),
  getProgrammeRules: (progId) => api.get(`/lms/programmes/${progId}/rules`),
  getCourses: (progId) => api.get(`/lms/programmes/${progId}/courses`),
  getRules: (progId) => api.get(`/lms/programmes/${progId}/rules`),
  getEnrolments: (studentId) => api.get(`/lms/students/${studentId}/enrolments`),
  getStats: () => api.get("/lms/stats"),
  createProgramme: (data) => api.post("/lms/programmes", data),
  createCourse: (progId, data) => api.post(`/lms/programmes/${progId}/courses`, data),
  enrolStudent: (studentId, data) => api.post(`/lms/students/${studentId}/enrolments`, data),
  updateEnrolment: (enrolmentId, data) => api.put(`/lms/enrolments/${enrolmentId}`, data),
};

export const financeApi = {
  getAccounts: (params) => api.get("/finance/accounts", { params }),
  getTransactions: (accountId) => api.get(`/finance/accounts/${accountId}/transactions`),
  addTransaction: (accountId, data) => api.post(`/finance/accounts/${accountId}/transactions`, data),
  getFeeStructures: (params) => api.get("/finance/fee-structures", { params }),
  getStats: () => api.get("/finance/stats"),
};

export const hrApi = {
  getStaff: (params) => api.get("/hr/staff", { params }),
  getSupervisorAssignments: () => api.get("/hr/supervisor-assignments"),
  getAssignments: () => api.get("/hr/supervisor-assignments"),
  getStats: () => api.get("/hr/stats"),
  createStaff: (data) => api.post("/hr/staff", data),
  updateStaff: (id, data) => api.put(`/hr/staff/${id}`, data),
  assignSupervisor: (data) => api.post("/hr/supervisor-assignments", data),
  reassignSupervisor: (assignmentId, data) => api.put(`/hr/supervisor-assignments/${assignmentId}/reassign`, data),
};

export const grantsApi = {
  getOpportunities: (params) => api.get("/grants/opportunities", { params }),
  getOpportunity: (id) => api.get(`/grants/opportunities/${id}`),
  createOpportunity: (data) => api.post("/grants/opportunities", data),
  updateOpportunity: (id, data) => api.put(`/grants/opportunities/${id}`, data),
  retireOpportunity: (id) => api.post(`/grants/opportunities/${id}/retire`),
  reactivateOpportunity: (id) => api.post(`/grants/opportunities/${id}/reactivate`),
  deleteOpportunity: (id) => api.delete(`/grants/opportunities/${id}`),
  batchRetireOpportunities: (ids) => api.post("/grants/opportunities/batch-retire", { ids }),
  batchDeleteOpportunities: (ids) => api.post("/grants/opportunities/batch-delete", { ids }),
  getCategories: (params) => api.get("/grants/categories", { params }),
  createCategory: (data) => api.post("/grants/categories", data),
  updateCategory: (id, data) => api.put(`/grants/categories/${id}`, data),
  importExcel: (file, params = {}) => {
    const form = new FormData();
    form.append("file", file);
    return api.post("/grants/import", form, {
      params,
      headers: { "Content-Type": "multipart/form-data" },
    });
  },
  getStats: () => api.get("/grants/stats"),
};

export default api;
