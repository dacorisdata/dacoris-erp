import { useState } from "react";
import {
  Dialog, DialogTitle, DialogContent, DialogActions,
  Button, TextField, MenuItem, Box,
} from "@mui/material";
import { grantsApi } from "../lib/api";

const EMPTY = {
  title: "",
  issued_by: "",
  application_deadline: "",
  description: "",
  source: "",
  category_id: "",
};

export default function AddGrantDialog({ open, onClose, onCreated, categories }) {
  const [form, setForm] = useState(EMPTY);
  const [saving, setSaving] = useState(false);
  const [error, setError] = useState("");

  const handleClose = () => {
    setForm(EMPTY);
    setError("");
    onClose();
  };

  const handleSave = async () => {
    if (!form.title.trim()) {
      setError("Opportunity title is required");
      return;
    }
    setSaving(true);
    setError("");
    try {
      await grantsApi.createOpportunity({
        title: form.title.trim(),
        issued_by: form.issued_by.trim() || null,
        application_deadline: form.application_deadline.trim() || null,
        description: form.description.trim() || null,
        source: form.source.trim() || null,
        category_id: form.category_id ? Number(form.category_id) : null,
      });
      setForm(EMPTY);
      onCreated();
      onClose();
    } catch (e) {
      setError(e.response?.data?.detail || "Failed to create grant opportunity");
    }
    setSaving(false);
  };

  return (
    <Dialog open={open} onClose={handleClose} maxWidth="sm" fullWidth>
      <DialogTitle>Add Grant Opportunity</DialogTitle>
      <DialogContent>
        <Box sx={{ display: "flex", flexDirection: "column", gap: 2, mt: 1 }}>
          <TextField
            label="Opportunity Title"
            value={form.title}
            onChange={(e) => setForm({ ...form, title: e.target.value })}
            required
            fullWidth
          />
          <TextField
            label="Issued by"
            value={form.issued_by}
            onChange={(e) => setForm({ ...form, issued_by: e.target.value })}
            fullWidth
          />
          <TextField
            label="Deadline of Application"
            value={form.application_deadline}
            onChange={(e) => setForm({ ...form, application_deadline: e.target.value })}
            fullWidth
            placeholder="e.g. 15 August 2026"
          />
          <TextField
            label="Description"
            value={form.description}
            onChange={(e) => setForm({ ...form, description: e.target.value })}
            fullWidth
            multiline
            minRows={3}
          />
          <TextField
            label="Source"
            value={form.source}
            onChange={(e) => setForm({ ...form, source: e.target.value })}
            fullWidth
            placeholder="https://..."
          />
          <TextField
            select
            label="Category"
            value={form.category_id}
            onChange={(e) => setForm({ ...form, category_id: e.target.value })}
            fullWidth
          >
            <MenuItem value="">None</MenuItem>
            {categories.map((c) => (
              <MenuItem key={c.id} value={c.id}>{c.name}</MenuItem>
            ))}
          </TextField>
          {error && (
            <Box sx={{ color: "error.main", fontSize: 14 }}>{error}</Box>
          )}
        </Box>
      </DialogContent>
      <DialogActions>
        <Button onClick={handleClose}>Cancel</Button>
        <Button variant="contained" onClick={handleSave} disabled={saving}>
          {saving ? "Saving…" : "Add Opportunity"}
        </Button>
      </DialogActions>
    </Dialog>
  );
}
