import { useEffect, useState } from "react";
import {
  Dialog, DialogTitle, DialogContent, DialogActions, Button, TextField,
  MenuItem, Box, Alert, CircularProgress,
} from "@mui/material";
import { hrApi, sisApi } from "../lib/api";
import { getUser } from "../lib/withAuth";

const USER_ROLES = [
  { value: "institution_admin", label: "Institution Admin (Programme Head)" },
  { value: "supervisor", label: "Supervisor (Academic — can be assigned to students)" },
  { value: "staff", label: "Staff (Administrative / Support)" },
];
const STAFF_TYPES = ["academic", "administrative", "technical"];
const EMPLOYMENT_TYPES = ["full_time", "part_time", "contract", "visiting"];

const empty = {
  first_name: "", last_name: "", email: "", password: "",
  user_role: "staff", department: "", role_title: "",
  staff_type: "administrative", specialization: "",
  employment_type: "full_time", join_date: new Date().toISOString().slice(0, 10),
  institution_id: "",
};

export default function AddStaffDialog({ open, onClose, onCreated }) {
  const [form, setForm] = useState(empty);
  const [institutions, setInstitutions] = useState([]);
  const [error, setError] = useState("");
  const [saving, setSaving] = useState(false);
  const isSuperAdmin = getUser()?.role === "super_admin";

  useEffect(() => {
    if (!open) return;
    setForm({
      ...empty,
      join_date: new Date().toISOString().slice(0, 10),
    });
    setError("");
    if (isSuperAdmin) {
      sisApi.getInstitutions().then(({ data }) => setInstitutions(data)).catch(() => {});
    }
  }, [open, isSuperAdmin]);

  function set(field) {
    return (e) => setForm((f) => ({ ...f, [field]: e.target.value }));
  }

  async function handleSubmit() {
    setError("");
    setSaving(true);
    try {
      const payload = { ...form };
      if (isSuperAdmin) {
        payload.institution_id = Number(form.institution_id);
      } else {
        delete payload.institution_id;
      }
      const { data } = await hrApi.createStaff(payload);
      onCreated?.(data);
      onClose();
    } catch (e) {
      setError(e?.response?.data?.detail || "Could not create staff member");
    }
    setSaving(false);
  }

  const canSubmit = form.first_name && form.last_name && form.email && form.password
    && (!isSuperAdmin || form.institution_id);

  return (
    <Dialog open={open} onClose={onClose} maxWidth="sm" fullWidth>
      <DialogTitle>Add New Staff Member</DialogTitle>
      <DialogContent>
        <Box sx={{ display: "flex", flexDirection: "column", gap: 2, mt: 1 }}>
          {error && <Alert severity="error">{error}</Alert>}

          {isSuperAdmin && (
            <TextField
              select label="Institution" fullWidth required
              value={form.institution_id} onChange={set("institution_id")}
            >
              <MenuItem value="">— Select institution —</MenuItem>
              {institutions.map((i) => (
                <MenuItem key={i.id} value={i.id}>{i.short_code} — {i.name}</MenuItem>
              ))}
            </TextField>
          )}

          <Box sx={{ display: "flex", gap: 2 }}>
            <TextField label="First Name" fullWidth value={form.first_name} onChange={set("first_name")} />
            <TextField label="Last Name" fullWidth value={form.last_name} onChange={set("last_name")} />
          </Box>

          <Box sx={{ display: "flex", gap: 2 }}>
            <TextField label="Email" type="email" fullWidth value={form.email} onChange={set("email")} />
            <TextField label="Temporary Password" fullWidth value={form.password} onChange={set("password")} />
          </Box>

          <TextField select label="Account Role" fullWidth value={form.user_role} onChange={set("user_role")}>
            {USER_ROLES.map((r) => <MenuItem key={r.value} value={r.value}>{r.label}</MenuItem>)}
          </TextField>

          <Box sx={{ display: "flex", gap: 2 }}>
            <TextField select label="Staff Type" fullWidth value={form.staff_type} onChange={set("staff_type")}>
              {STAFF_TYPES.map((t) => <MenuItem key={t} value={t}>{t}</MenuItem>)}
            </TextField>
            <TextField select label="Employment Type" fullWidth value={form.employment_type} onChange={set("employment_type")}>
              {EMPLOYMENT_TYPES.map((t) => <MenuItem key={t} value={t}>{t.replace("_", " ")}</MenuItem>)}
            </TextField>
          </Box>

          <Box sx={{ display: "flex", gap: 2 }}>
            <TextField label="Department" fullWidth value={form.department} onChange={set("department")} />
            <TextField label="Job Title" fullWidth value={form.role_title} onChange={set("role_title")} />
          </Box>

          <Box sx={{ display: "flex", gap: 2 }}>
            <TextField label="Specialization" fullWidth value={form.specialization} onChange={set("specialization")} />
            <TextField
              label="Join Date" type="date" fullWidth value={form.join_date}
              onChange={set("join_date")} InputLabelProps={{ shrink: true }}
            />
          </Box>

          {form.staff_type === "academic" && (
            <Box sx={{ display: "flex", gap: 2 }}>
              <TextField
                label="Max MSc Students" type="number" fullWidth
                value={form.max_msc_students ?? 6} onChange={set("max_msc_students")}
              />
              <TextField
                label="Max PhD Students" type="number" fullWidth
                value={form.max_phd_students ?? 4} onChange={set("max_phd_students")}
              />
            </Box>
          )}
        </Box>
      </DialogContent>
      <DialogActions sx={{ px: 3, pb: 2 }}>
        <Button onClick={onClose}>Cancel</Button>
        <Button variant="contained" onClick={handleSubmit} disabled={saving || !canSubmit}>
          {saving ? <CircularProgress size={20} /> : "Add Staff"}
        </Button>
      </DialogActions>
    </Dialog>
  );
}
