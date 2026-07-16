import { useEffect, useMemo, useState } from "react";
import {
  Dialog, DialogTitle, DialogContent, DialogActions, Button, TextField,
  MenuItem, Box, Alert, CircularProgress, Typography,
} from "@mui/material";
import { hrApi } from "../lib/api";

export default function SupervisorAssignDialog({ open, onClose, students, staff, assignments, onSaved }) {
  const [studentId, setStudentId] = useState("");
  const [leadId, setLeadId] = useState("");
  const [coId, setCoId] = useState("");
  const [reason, setReason] = useState("");
  const [error, setError] = useState("");
  const [saving, setSaving] = useState(false);

  const academicStaff = useMemo(() => staff.filter((s) => s.staff_type === "academic"), [staff]);
  const existing = useMemo(
    () => assignments.find((a) => a.student_id === Number(studentId)),
    [assignments, studentId]
  );

  useEffect(() => {
    if (!open) return;
    setStudentId(""); setLeadId(""); setCoId(""); setReason(""); setError("");
  }, [open]);

  useEffect(() => {
    if (existing) {
      setLeadId(existing.lead_supervisor_id || "");
      setCoId(existing.co_supervisor_id || "");
    } else {
      setLeadId(""); setCoId("");
    }
  }, [existing]);

  async function handleSubmit() {
    setError("");
    setSaving(true);
    try {
      if (existing) {
        await hrApi.reassignSupervisor(existing.id, {
          lead_supervisor_id: leadId ? Number(leadId) : undefined,
          co_supervisor_id: coId === "" ? undefined : Number(coId),
          reason,
        });
      } else {
        await hrApi.assignSupervisor({
          student_id: Number(studentId),
          lead_supervisor_id: Number(leadId),
          co_supervisor_id: coId ? Number(coId) : null,
          notes: reason,
        });
      }
      onSaved?.();
      onClose();
    } catch (e) {
      setError(e?.response?.data?.detail || "Could not save supervisor assignment");
    }
    setSaving(false);
  }

  return (
    <Dialog open={open} onClose={onClose} maxWidth="sm" fullWidth>
      <DialogTitle>{existing ? "Reassign Supervisor" : "Assign Supervisor"}</DialogTitle>
      <DialogContent>
        <Box sx={{ display: "flex", flexDirection: "column", gap: 2, mt: 1 }}>
          {error && <Alert severity="error">{error}</Alert>}

          <TextField select label="Student" fullWidth value={studentId} onChange={(e) => setStudentId(e.target.value)}>
            {students.map((s) => (
              <MenuItem key={s.id} value={s.id}>{s.first_name} {s.last_name} ({s.student_number})</MenuItem>
            ))}
          </TextField>

          {studentId && existing && (
            <Alert severity="info">
              This student already has a supervisor assignment — saving will reassign it and keep an audit note.
            </Alert>
          )}

          <TextField select label="Lead Supervisor" fullWidth value={leadId} onChange={(e) => setLeadId(e.target.value)}>
            {academicStaff.map((s) => (
              <MenuItem key={s.id} value={s.id}>{s.first_name} {s.last_name} — {s.department}</MenuItem>
            ))}
          </TextField>

          <TextField select label="Co-Supervisor (optional)" fullWidth value={coId} onChange={(e) => setCoId(e.target.value)}>
            <MenuItem value="">— None —</MenuItem>
            {academicStaff.filter((s) => s.id !== Number(leadId)).map((s) => (
              <MenuItem key={s.id} value={s.id}>{s.first_name} {s.last_name} — {s.department}</MenuItem>
            ))}
          </TextField>

          <TextField
            label={existing ? "Reason for reassignment" : "Notes"} fullWidth multiline minRows={2}
            value={reason} onChange={(e) => setReason(e.target.value)}
          />

          <Typography variant="caption" color="text.secondary">
            Assigning a lead supervisor automatically completes the Supervisor Assignment journey stage.
          </Typography>
        </Box>
      </DialogContent>
      <DialogActions sx={{ px: 3, pb: 2 }}>
        <Button onClick={onClose}>Cancel</Button>
        <Button variant="contained" onClick={handleSubmit} disabled={saving || !studentId || !leadId}>
          {saving ? <CircularProgress size={20} /> : existing ? "Save Reassignment" : "Assign"}
        </Button>
      </DialogActions>
    </Dialog>
  );
}
