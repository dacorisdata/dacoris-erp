import { useRef, useState } from "react";
import {
  Dialog, DialogTitle, DialogContent, DialogActions,
  Button, TextField, MenuItem, Box, Typography, Alert,
} from "@mui/material";
import UploadFileIcon from "@mui/icons-material/UploadFile";
import { grantsApi } from "../lib/api";

export default function GrantImportDialog({ open, onClose, onImported, categories }) {
  const fileRef = useRef(null);
  const [file, setFile] = useState(null);
  const [categoryId, setCategoryId] = useState("");
  const [uploading, setUploading] = useState(false);
  const [result, setResult] = useState(null);
  const [error, setError] = useState("");

  const handleClose = () => {
    setFile(null);
    setCategoryId("");
    setResult(null);
    setError("");
    if (fileRef.current) fileRef.current.value = "";
    onClose();
  };

  const handleImport = async () => {
    if (!file) {
      setError("Please select an Excel file");
      return;
    }
    setUploading(true);
    setError("");
    setResult(null);
    try {
      const params = categoryId ? { category_id: categoryId } : {};
      const { data } = await grantsApi.importExcel(file, params);
      setResult(data);
      onImported();
    } catch (e) {
      setError(e.response?.data?.detail || "Import failed");
    }
    setUploading(false);
  };

  return (
    <Dialog open={open} onClose={handleClose} maxWidth="sm" fullWidth>
      <DialogTitle>Batch Upload from Excel</DialogTitle>
      <DialogContent>
        <Box sx={{ display: "flex", flexDirection: "column", gap: 2, mt: 1 }}>
          <Typography variant="body2" color="text.secondary">
            Upload an Excel file with columns: Name of Organization, Issued by,
            Deadline of Application, Value (description), and an optional SOURCE row.
          </Typography>
          <Button
            variant="outlined"
            component="label"
            startIcon={<UploadFileIcon />}
          >
            {file ? file.name : "Choose Excel file (.xlsx)"}
            <input
              ref={fileRef}
              type="file"
              hidden
              accept=".xlsx,.xls"
              onChange={(e) => setFile(e.target.files?.[0] || null)}
            />
          </Button>
          <TextField
            select
            label="Assign to category (optional)"
            value={categoryId}
            onChange={(e) => setCategoryId(e.target.value)}
            fullWidth
          >
            <MenuItem value="">None</MenuItem>
            {categories.map((c) => (
              <MenuItem key={c.id} value={c.id}>{c.name}</MenuItem>
            ))}
          </TextField>
          {error && <Alert severity="error">{error}</Alert>}
          {result && (
            <Alert severity="success">
              Imported {result.imported} opportunities
              {result.skipped > 0 ? ` (${result.skipped} skipped as duplicates)` : ""}.
            </Alert>
          )}
        </Box>
      </DialogContent>
      <DialogActions>
        <Button onClick={handleClose}>Close</Button>
        <Button variant="contained" onClick={handleImport} disabled={uploading || !file}>
          {uploading ? "Importing…" : "Import"}
        </Button>
      </DialogActions>
    </Dialog>
  );
}
