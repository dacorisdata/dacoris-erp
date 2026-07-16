import { useEffect, useState } from "react";
import {
  Box, Typography, Paper, Table, TableHead, TableRow, TableCell,
  TableBody, Chip, TextField, MenuItem, Select, FormControl, InputLabel,
  TablePagination, IconButton, Tooltip, InputAdornment, CircularProgress, Button,
} from "@mui/material";
import SearchIcon from "@mui/icons-material/Search";
import VisibilityIcon from "@mui/icons-material/Visibility";
import PersonAddIcon from "@mui/icons-material/PersonAdd";
import { useRouter } from "next/router";
import Layout from "../../components/Layout";
import AddStudentDialog from "../../components/AddStudentDialog";
import { sisApi } from "../../lib/api";
import { getUser } from "../../lib/withAuth";

const STUDENT_MANAGEMENT_ROLES = ["super_admin", "institution_admin", "staff"];

const STAGE_COLORS = {
  1: "#1F4E79", 2: "#2E75B6", 3: "#44A0D4", 4: "#70AD47",
  5: "#92D050", 6: "#FFC000", 7: "#ED7D31", 8: "#FF6B6B",
  9: "#C55A11", 10: "#843C0C", 11: "#7030A0", 12: "#9DC3E6",
  13: "#548235", 14: "#1E4620",
};

const STATUS_CHIP = {
  active: { color: "success", label: "Active" },
  suspended: { color: "warning", label: "Suspended" },
  graduated: { color: "default", label: "Graduated" },
  withdrawn: { color: "error", label: "Withdrawn" },
  deferred: { color: "info", label: "Deferred" },
};

export default function SISStudents() {
  const router = useRouter();
  const [rows, setRows] = useState([]);
  const [total, setTotal] = useState(0);
  const [page, setPage] = useState(0);
  const [rowsPerPage] = useState(15);
  const [loading, setLoading] = useState(false);
  const [search, setSearch] = useState("");
  const [levelFilter, setLevelFilter] = useState("");
  const [statusFilter, setStatusFilter] = useState("");
  const [cohortFilter, setCohortFilter] = useState("");
  const [addOpen, setAddOpen] = useState(false);
  const user = getUser();
  const canManageStudents = user && STUDENT_MANAGEMENT_ROLES.includes(user.role);

  async function fetchStudents() {
    setLoading(true);
    try {
      const params = {
        skip: page * rowsPerPage, limit: rowsPerPage,
        level: levelFilter || undefined,
        status: statusFilter || undefined,
        cohort_year: cohortFilter || undefined,
      };
      const { data } = await sisApi.getStudents(params);
      setRows(data.students || data);
      setTotal(data.total || (data.students || data).length);
    } catch {}
    setLoading(false);
  }

  useEffect(() => { fetchStudents(); }, [page, levelFilter, statusFilter, cohortFilter]);

  const filtered = search
    ? rows.filter((r) =>
        `${r.first_name} ${r.last_name} ${r.student_number} ${r.email}`
          .toLowerCase().includes(search.toLowerCase())
      )
    : rows;

  return (
    <Layout>
      <Box sx={{ display: "flex", justifyContent: "space-between", alignItems: "flex-start", mb: 3 }}>
        <Box>
          <Typography variant="h5" sx={{ fontWeight: 700 }}>
            Student Information System
          </Typography>
          <Typography variant="body2" color="text.secondary">
            Enrolled postgraduate students across all institutions
          </Typography>
        </Box>
        {canManageStudents && (
          <Button variant="contained" startIcon={<PersonAddIcon />} onClick={() => setAddOpen(true)}>
            Add Student
          </Button>
        )}
      </Box>

      <AddStudentDialog open={addOpen} onClose={() => setAddOpen(false)} onCreated={fetchStudents} />

      <Paper sx={{ p: 2, mb: 2 }}>
        <Box sx={{ display: "flex", gap: 2, flexWrap: "wrap", alignItems: "center" }}>
          <TextField
            size="small" placeholder="Search name / number / email…"
            value={search} onChange={(e) => setSearch(e.target.value)}
            sx={{ minWidth: 260 }}
            InputProps={{
              startAdornment: (
                <InputAdornment position="start"><SearchIcon fontSize="small" /></InputAdornment>
              ),
            }}
          />
          <FormControl size="small" sx={{ minWidth: 130 }}>
            <InputLabel>Level</InputLabel>
            <Select value={levelFilter} label="Level" onChange={(e) => setLevelFilter(e.target.value)}>
              <MenuItem value="">All</MenuItem>
              <MenuItem value="msc">MSc</MenuItem>
              <MenuItem value="phd">PhD</MenuItem>
              <MenuItem value="mba">MBA</MenuItem>
              <MenuItem value="pgdip">PGDip</MenuItem>
            </Select>
          </FormControl>
          <FormControl size="small" sx={{ minWidth: 130 }}>
            <InputLabel>Status</InputLabel>
            <Select value={statusFilter} label="Status" onChange={(e) => setStatusFilter(e.target.value)}>
              <MenuItem value="">All</MenuItem>
              <MenuItem value="active">Active</MenuItem>
              <MenuItem value="graduated">Graduated</MenuItem>
              <MenuItem value="suspended">Suspended</MenuItem>
              <MenuItem value="withdrawn">Withdrawn</MenuItem>
            </Select>
          </FormControl>
          <FormControl size="small" sx={{ minWidth: 110 }}>
            <InputLabel>Cohort</InputLabel>
            <Select value={cohortFilter} label="Cohort" onChange={(e) => setCohortFilter(e.target.value)}>
              <MenuItem value="">All</MenuItem>
              <MenuItem value="2025">2025</MenuItem>
              <MenuItem value="2026">2026</MenuItem>
            </Select>
          </FormControl>
        </Box>
      </Paper>

      <Paper>
        <Table size="small">
          <TableHead>
            <TableRow sx={{ background: "#1F4E79" }}>
              {["Student #", "Name", "Institution", "Programme", "Level", "Stage", "Status", "Cohort", ""].map((h) => (
                <TableCell key={h} sx={{ color: "#fff", fontWeight: 600, fontSize: 12 }}>{h}</TableCell>
              ))}
            </TableRow>
          </TableHead>
          <TableBody>
            {loading ? (
              <TableRow>
                <TableCell colSpan={9} sx={{ textAlign: "center", py: 4 }}>
                  <CircularProgress size={24} />
                </TableCell>
              </TableRow>
            ) : filtered.length === 0 ? (
              <TableRow>
                <TableCell colSpan={9} sx={{ textAlign: "center", py: 4, color: "text.secondary" }}>
                  No students found
                </TableCell>
              </TableRow>
            ) : (
              filtered.map((s) => (
                <TableRow key={s.id} hover>
                  <TableCell sx={{ fontFamily: "monospace", fontSize: 11 }}>{s.student_number}</TableCell>
                  <TableCell sx={{ fontWeight: 500 }}>{s.first_name} {s.last_name}</TableCell>
                  <TableCell sx={{ fontSize: 12 }}>{s.institution?.short_code || "—"}</TableCell>
                  <TableCell sx={{ fontSize: 12 }}>{s.programme_code || "—"}</TableCell>
                  <TableCell>
                    <Chip label={(s.degree_level || "").toUpperCase()} size="small"
                      sx={{ fontSize: 10, bgcolor: "#EBF5FB", color: "#1F4E79", fontWeight: 700 }} />
                  </TableCell>
                  <TableCell>
                    {s.current_stage ? (
                      <Chip
                        label={`S${s.current_stage}`} size="small"
                        sx={{ fontSize: 10, bgcolor: STAGE_COLORS[s.current_stage], color: "#fff", fontWeight: 700 }}
                      />
                    ) : "—"}
                  </TableCell>
                  <TableCell>
                    <Chip
                      label={STATUS_CHIP[s.status]?.label || s.status}
                      color={STATUS_CHIP[s.status]?.color || "default"}
                      size="small" sx={{ fontSize: 10 }}
                    />
                  </TableCell>
                  <TableCell sx={{ fontSize: 12 }}>{s.cohort_year}</TableCell>
                  <TableCell>
                    <Tooltip title="View Profile">
                      <IconButton size="small" onClick={() => router.push(`/sis/${s.id}`)}>
                        <VisibilityIcon fontSize="small" />
                      </IconButton>
                    </Tooltip>
                  </TableCell>
                </TableRow>
              ))
            )}
          </TableBody>
        </Table>
        <TablePagination
          component="div" count={total} page={page} rowsPerPage={rowsPerPage}
          onPageChange={(_, p) => setPage(p)}
          rowsPerPageOptions={[15]}
        />
      </Paper>
    </Layout>
  );
}
