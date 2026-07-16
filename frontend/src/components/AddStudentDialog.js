import { useEffect, useState } from "react";
import {
  Dialog, DialogTitle, DialogContent, DialogActions, Button, TextField,
  MenuItem, Box, Alert, CircularProgress,
} from "@mui/material";
import { lmsApi, sisApi } from "../lib/api";
import { getUser } from "../lib/withAuth";

const STUDENT_TYPES = ["local", "international"];
const STUDY_MODES = ["full_time", "part_time"];

const empty = {
  first_name: "", last_name: "", email: "", password: "",
  gender: "", nationality: "", student_type: "local",
  institution_id: "", programme_id: "",
  cohort_year: new Date().getFullYear(),
  enrolment_date: new Date().toISOString().slice(0, 10),
  study_mode: "full_time",
};

export default function AddStudentDialog({ open, onClose, onCreated }) {
  const [form, setForm] = useState(empty);
  const [institutions, setInstitutions] = useState([]);
  const [programmes, setProgrammes] = useState([]);
  const [error, setError] = useState("");
  const [saving, setSaving] = useState(false);
  const isSuperAdmin = getUser()?.role === "super_admin";

  useEffect(() => {
    if (!open) return;
    setForm({
      ...empty,
      cohort_year: new Date().getFullYear(),
      enrolment_date: new Date().toISOString().slice(0, 10),
    });
    setError("");
    setProgrammes([]);
    if (isSuperAdmin) {
      sisApi.getInstitutions().then(({ data }) => setInstitutions(data)).catch(() => {});
    } else {
      lmsApi.getProgrammes().then(({ data }) => setProgrammes(data)).catch(() => {});
    }
  }, [open, isSuperAdmin]);

  useEffect(() => {
    if (!open || !isSuperAdmin || !form.institution_id) return;
    lmsApi.getProgrammes({ institution_id: form.institution_id })
      .then(({ data }) => setProgrammes(data))
      .catch(() => setProgrammes([]));
  }, [open, isSuperAdmin, form.institution_id]);

  function set(field) {
    return (e) => setForm((f) => ({ ...f, [field]: e.target.value }));
  }

  function handleInstitutionChange(e) {
    setForm((f) => ({ ...f, institution_id: e.target.value, programme_id: "" }));
  }

  async function handleSubmit() {
    setError("");
    setSaving(true);
    try {
      const payload = {
        ...form,
        cohort_year: Number(form.cohort_year),
        programme_id: form.programme_id || null,
      };
      if (isSuperAdmin) {
        payload.institution_id = Number(form.institution_id);
      } else {
        delete payload.institution_id;
      }
      const { data } = await sisApi.createStudent(payload);
      onCreated?.(data);
      onClose();
    } catch (e) {
      setError(e?.response?.data?.detail || "Could not create student");
    }
    setSaving(false);
  }

  const canSubmit = form.first_name && form.last_name && form.email && form.password
    && (!isSuperAdmin || form.institution_id);

  return (
    <Dialog open={open} onClose={onClose} maxWidth="sm" fullWidth>
      <DialogTitle>Add New Student</DialogTitle>
      <DialogContent>
        <Box sx={{ display: "flex", flexDirection: "column", gap: 2, mt: 1 }}>
          {error && <Alert severity="error">{error}</Alert>}

          {isSuperAdmin && (
            <TextField
              select label="Institution" fullWidth required
              value={form.institution_id} onChange={handleInstitutionChange}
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
            <TextField label="Temporary Password" type="text" fullWidth value={form.password} onChange={set("password")} />
          </Box>

          <Box sx={{ display: "flex", gap: 2 }}>
            <TextField label="Gender" fullWidth value={form.gender} onChange={set("gender")} />
            <TextField label="Nationality" fullWidth value={form.nationality} onChange={set("nationality")} />
          </Box>

          <Box sx={{ display: "flex", gap: 2 }}>
            <TextField select label="Student Type" fullWidth value={form.student_type} onChange={set("student_type")}>
              {STUDENT_TYPES.map((t) => <MenuItem key={t} value={t}>{t}</MenuItem>)}
            </TextField>
            <TextField select label="Study Mode" fullWidth value={form.study_mode} onChange={set("study_mode")}>
              {STUDY_MODES.map((m) => <MenuItem key={m} value={m}>{m.replace("_", " ")}</MenuItem>)}
            </TextField>
          </Box>

          <TextField
            select label="Programme" fullWidth value={form.programme_id} onChange={set("programme_id")}
            disabled={isSuperAdmin && !form.institution_id}
          >
            <MenuItem value="">— None yet —</MenuItem>
            {programmes.map((p) => (
              <MenuItem key={p.id} value={p.id}>{p.code} — {p.name}</MenuItem>
            ))}
          </TextField>

          <Box sx={{ display: "flex", gap: 2 }}>
            <TextField label="Cohort Year" type="number" fullWidth value={form.cohort_year} onChange={set("cohort_year")} />
            <TextField
              label="Enrolment Date" type="date" fullWidth value={form.enrolment_date}
              onChange={set("enrolment_date")} InputLabelProps={{ shrink: true }}
            />
          </Box>
        </Box>
      </DialogContent>
      <DialogActions sx={{ px: 3, pb: 2 }}>
        <Button onClick={onClose}>Cancel</Button>
        <Button variant="contained" onClick={handleSubmit} disabled={saving || !canSubmit}>
          {saving ? <CircularProgress size={20} /> : "Add Student"}
        </Button>
      </DialogActions>
    </Dialog>
  );
}
