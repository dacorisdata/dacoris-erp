import { useEffect, useState, useCallback } from "react";
import {
  Box, Typography, Paper, Table, TableHead, TableRow, TableCell,
  TableBody, Chip, Tab, Tabs, Avatar, CircularProgress,
  InputAdornment, TextField, Button,
} from "@mui/material";
import SearchIcon from "@mui/icons-material/Search";
import PersonAddIcon from "@mui/icons-material/PersonAdd";
import SupervisorAccountIcon from "@mui/icons-material/SupervisorAccount";
import Layout from "../../components/Layout";
import AddStaffDialog from "../../components/AddStaffDialog";
import SupervisorAssignDialog from "../../components/SupervisorAssignDialog";
import { hrApi, sisApi } from "../../lib/api";
import { getUser } from "../../lib/withAuth";

const STAFF_TYPE_COLOR = {
  academic: "#1F4E79", administrative: "#C55A11", technical: "#70AD47",
  research: "#7030A0", support: "#2E75B6",
};

const STAFF_MANAGEMENT_ROLES = ["super_admin", "institution_admin"];

function initials(first, last) {
  return `${(first || "?")[0]}${(last || "?")[0]}`.toUpperCase();
}

export default function HRPage() {
  const [tab, setTab] = useState(0);
  const [staff, setStaff] = useState([]);
  const [assignments, setAssignments] = useState([]);
  const [students, setStudents] = useState([]);
  const [stats, setHrStats] = useState(null);
  const [loading, setLoading] = useState(true);
  const [search, setSearch] = useState("");
  const [addStaffOpen, setAddStaffOpen] = useState(false);
  const [assignOpen, setAssignOpen] = useState(false);
  const user = getUser();
  const canManage = user && STAFF_MANAGEMENT_ROLES.includes(user.role);

  const load = useCallback(async () => {
    try {
      const [s, a, st, stu] = await Promise.all([
        hrApi.getStaff(),
        hrApi.getSupervisorAssignments(),
        hrApi.getStats(),
        sisApi.getStudents({ limit: 200 }),
      ]);
      setStaff(s.data);
      setAssignments(a.data);
      setHrStats(st.data);
      setStudents(stu.data.students || stu.data);
    } catch {}
    setLoading(false);
  }, []);

  useEffect(() => { load(); }, [load]);

  const filteredStaff = search
    ? staff.filter((s) =>
        `${s.first_name} ${s.last_name} ${s.email} ${s.department}`
          .toLowerCase().includes(search.toLowerCase())
      )
    : staff;

  return (
    <Layout>
      <Box sx={{ display: "flex", justifyContent: "space-between", alignItems: "flex-start", mb: 3, flexWrap: "wrap", gap: 1 }}>
        <Box>
          <Typography variant="h5" sx={{ fontWeight: 700 }}>HR Management System</Typography>
          <Typography variant="body2" color="text.secondary">Staff directory and supervisor assignments</Typography>
        </Box>
        {canManage && (
          <Box sx={{ display: "flex", gap: 1 }}>
            <Button variant="outlined" startIcon={<SupervisorAccountIcon />} onClick={() => setAssignOpen(true)}>
              Assign / Reassign Supervisor
            </Button>
            <Button variant="contained" startIcon={<PersonAddIcon />} onClick={() => setAddStaffOpen(true)}>
              Add Staff
            </Button>
          </Box>
        )}
      </Box>

      <AddStaffDialog open={addStaffOpen} onClose={() => setAddStaffOpen(false)} onCreated={load} />
      <SupervisorAssignDialog
        open={assignOpen} onClose={() => setAssignOpen(false)}
        students={students} staff={staff} assignments={assignments} onSaved={load}
      />

      {stats && (
        <Box sx={{ display: "flex", flexWrap: "wrap", gap: 2, mb: 3 }}>
          {[
            ["Total Staff", stats.total_staff],
            ["Supervisors", stats.total_supervisors],
            ["Active Assignments", stats.active_assignments],
            ["Avg Load", stats.avg_supervisor_load != null ? `${Number(stats.avg_supervisor_load).toFixed(1)} students` : "—"],
          ].map(([label, val]) => (
            <Paper key={label} sx={{ p: 2, textAlign: "center", flex: "1 1 200px", minWidth: 160 }}>
              <Typography variant="h4" color="primary" sx={{ fontWeight: 800 }}>{val ?? "—"}</Typography>
              <Typography variant="body2" color="text.secondary">{label}</Typography>
            </Paper>
          ))}
        </Box>
      )}

      <Paper>
        <Tabs value={tab} onChange={(_, v) => setTab(v)} sx={{ borderBottom: 1, borderColor: "divider", px: 2 }}>
          <Tab label="Staff Directory" />
          <Tab label="Supervisor Assignments" />
        </Tabs>

        {tab === 0 && (
          <Box sx={{ p: 2 }}>
            <TextField
              size="small" placeholder="Search name / email / department…"
              value={search} onChange={(e) => setSearch(e.target.value)}
              sx={{ mb: 2, maxWidth: 320 }}
              InputProps={{
                startAdornment: (
                  <InputAdornment position="start"><SearchIcon fontSize="small" /></InputAdornment>
                ),
              }}
            />
            {loading ? (
              <Box sx={{ textAlign: "center", py: 4 }}><CircularProgress /></Box>
            ) : (
              <Table size="small">
                <TableHead>
                  <TableRow sx={{ background: "#C55A11" }}>
                    {["", "Name", "Institution", "Title", "Department", "Type", "Specialization", "Can Supervise"].map((h) => (
                      <TableCell key={h} sx={{ color: "#fff", fontWeight: 600, fontSize: 12 }}>{h}</TableCell>
                    ))}
                  </TableRow>
                </TableHead>
                <TableBody>
                  {filteredStaff.map((s) => (
                    <TableRow key={s.id} hover>
                      <TableCell>
                        <Avatar
                          sx={{
                            width: 30, height: 30, fontSize: 12,
                            bgcolor: STAFF_TYPE_COLOR[s.staff_type] || "#999",
                          }}
                        >
                          {initials(s.first_name, s.last_name)}
                        </Avatar>
                      </TableCell>
                      <TableCell sx={{ fontWeight: 500, fontSize: 12 }}>
                        {s.title ? `${s.title} ` : ""}{s.first_name} {s.last_name}
                      </TableCell>
                      <TableCell sx={{ fontSize: 11 }}>{s.institution?.short_code || "—"}</TableCell>
                      <TableCell sx={{ fontSize: 11 }}>{s.job_title || "—"}</TableCell>
                      <TableCell sx={{ fontSize: 11 }}>{s.department || "—"}</TableCell>
                      <TableCell>
                        <Chip
                          label={s.staff_type}
                          size="small"
                          sx={{
                            fontSize: 9, fontWeight: 700, textTransform: "capitalize",
                            bgcolor: STAFF_TYPE_COLOR[s.staff_type] || "#999", color: "#fff",
                          }}
                        />
                      </TableCell>
                      <TableCell sx={{ fontSize: 11 }}>{s.specialization || "—"}</TableCell>
                      <TableCell>
                        <Chip
                          label={s.can_supervise ? "Yes" : "No"}
                          color={s.can_supervise ? "success" : "default"}
                          size="small" sx={{ fontSize: 10 }}
                        />
                      </TableCell>
                    </TableRow>
                  ))}
                </TableBody>
              </Table>
            )}
          </Box>
        )}

        {tab === 1 && (
          <Box sx={{ p: 2 }}>
            {loading ? (
              <Box sx={{ textAlign: "center", py: 4 }}><CircularProgress /></Box>
            ) : (
              <Table size="small">
                <TableHead>
                  <TableRow sx={{ background: "#F0F4F8" }}>
                    {["Student", "Institution", "Programme", "Lead Supervisor", "Co-Supervisor", "Assigned", "Status"].map((h) => (
                      <TableCell key={h} sx={{ fontWeight: 600, fontSize: 11 }}>{h}</TableCell>
                    ))}
                  </TableRow>
                </TableHead>
                <TableBody>
                  {assignments.map((a) => (
                    <TableRow key={a.id} hover>
                      <TableCell sx={{ fontSize: 12, fontWeight: 500 }}>{a.student_name || `Student #${a.student_id}`}</TableCell>
                      <TableCell sx={{ fontSize: 11 }}>{a.institution_code || "—"}</TableCell>
                      <TableCell sx={{ fontSize: 11 }}>{a.programme_code || "—"}</TableCell>
                      <TableCell sx={{ fontSize: 12 }}>
                        <Box sx={{ display: "flex", alignItems: "center", gap: 1 }}>
                          <Avatar sx={{ width: 24, height: 24, fontSize: 10, bgcolor: "#1F4E79" }}>
                            {(a.lead_supervisor_name || "?")[0]}
                          </Avatar>
                          {a.lead_supervisor_name || "—"}
                        </Box>
                      </TableCell>
                      <TableCell sx={{ fontSize: 12 }}>{a.co_supervisor_name || "—"}</TableCell>
                      <TableCell sx={{ fontSize: 11 }}>{a.assigned_at ? new Date(a.assigned_at).toLocaleDateString() : "—"}</TableCell>
                      <TableCell>
                        <Chip
                          label={a.is_active ? "Active" : "Inactive"}
                          color={a.is_active ? "success" : "default"}
                          size="small" sx={{ fontSize: 10 }}
                        />
                      </TableCell>
                    </TableRow>
                  ))}
                </TableBody>
              </Table>
            )}
          </Box>
        )}
      </Paper>
    </Layout>
  );
}
