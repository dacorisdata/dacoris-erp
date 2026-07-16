import { useEffect, useState } from "react";
import {
  Dialog, DialogTitle, DialogContent, DialogActions, Button, TextField,
  MenuItem, Box, Alert, CircularProgress, Typography,
} from "@mui/material";
import { sisApi } from "../lib/api";

const STATUSES = ["not_started", "in_progress", "completed", "deferred", "failed"];

export default function JourneyStageEditDialog({ open, onClose, studentId, stage, onUpdated }) {
  const [status, setStatus] = useState("not_started");
  const [notes, setNotes] = useState("");
  const [supervisorComments, setSupervisorComments] = useState("");
  const [error, setError] = useState("");
  const [saving, setSaving] = useState(false);

  useEffect(() => {
    if (!open || !stage) return;
    setStatus(stage.status || "not_started");
    setNotes(stage.notes || "");
    setSupervisorComments(stage.supervisor_comments || "");
    setError("");
  }, [open, stage]);

  async function handleSubmit() {
    setError("");
    setSaving(true);
    try {
      const payload = { status, notes, supervisor_comments: supervisorComments };
      if (status === "completed") payload.completion_date = new Date().toISOString().slice(0, 10);
      if (status === "in_progress" && !stage.started_at) payload.start_date = new Date().toISOString().slice(0, 10);
      const { data } = await sisApi.updateJourneyStage(studentId, stage.stage_number, payload);
      onUpdated?.(data);
      onClose();
    } catch (e) {
      setError(e?.response?.data?.detail || "Could not update this stage");
    }
    setSaving(false);
  }

  return (
    <Dialog open={open} onClose={onClose} maxWidth="xs" fullWidth>
      <DialogTitle>Update Stage: {stage?.stage_name}</DialogTitle>
      <DialogContent>
        <Box sx={{ display: "flex", flexDirection: "column", gap: 2, mt: 1 }}>
          {error && <Alert severity="error">{error}</Alert>}
          <TextField select label="Status" fullWidth value={status} onChange={(e) => setStatus(e.target.value)}>
            {STATUSES.map((s) => <MenuItem key={s} value={s}>{s.replace("_", " ")}</MenuItem>)}
          </TextField>
          <TextField label="Notes" fullWidth multiline minRows={2} value={notes} onChange={(e) => setNotes(e.target.value)} />
          <TextField
            label="Supervisor Comments" fullWidth multiline minRows={2}
            value={supervisorComments} onChange={(e) => setSupervisorComments(e.target.value)}
          />
          <Typography variant="caption" color="text.secondary">
            Coursework and Supervisor Assignment stages are computed automatically from enrolment/supervisor
            records and can't be edited here.
          </Typography>
        </Box>
      </DialogContent>
      <DialogActions sx={{ px: 3, pb: 2 }}>
        <Button onClick={onClose}>Cancel</Button>
        <Button variant="contained" onClick={handleSubmit} disabled={saving}>
          {saving ? <CircularProgress size={20} /> : "Save"}
        </Button>
      </DialogActions>
    </Dialog>
  );
}
