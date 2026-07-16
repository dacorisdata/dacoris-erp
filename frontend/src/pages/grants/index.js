import { useCallback, useEffect, useState } from "react";
import {
  Box, Typography, Paper, Table, TableHead, TableRow, TableCell,
  TableBody, Chip, Tab, Tabs, CircularProgress, InputAdornment,
  TextField, Button, MenuItem, IconButton, Tooltip, Link,
  Checkbox, Dialog, DialogTitle, DialogContent, DialogActions, Alert,
} from "@mui/material";
import SearchIcon from "@mui/icons-material/Search";
import AddIcon from "@mui/icons-material/Add";
import UploadFileIcon from "@mui/icons-material/UploadFile";
import CategoryIcon from "@mui/icons-material/Category";
import ArchiveIcon from "@mui/icons-material/Archive";
import UnarchiveIcon from "@mui/icons-material/Unarchive";
import DeleteIcon from "@mui/icons-material/Delete";
import Layout from "../../components/Layout";
import AddGrantDialog from "../../components/AddGrantDialog";
import AddGrantCategoryDialog from "../../components/AddGrantCategoryDialog";
import GrantImportDialog from "../../components/GrantImportDialog";
import { grantsApi } from "../../lib/api";
import { getUser } from "../../lib/withAuth";

const GRANTS_MANAGEMENT_ROLES = ["super_admin", "institution_admin", "grants_manager"];

const STATUS_COLOR = {
  active: "success",
  retired: "default",
};

export default function GrantsPage() {
  const [tab, setTab] = useState(0);
  const [opportunities, setOpportunities] = useState([]);
  const [categories, setCategories] = useState([]);
  const [stats, setStats] = useState(null);
  const [loading, setLoading] = useState(true);
  const [search, setSearch] = useState("");
  const [statusFilter, setStatusFilter] = useState("active");
  const [categoryFilter, setCategoryFilter] = useState("");
  const [addOpen, setAddOpen] = useState(false);
  const [categoryOpen, setCategoryOpen] = useState(false);
  const [importOpen, setImportOpen] = useState(false);
  const [selected, setSelected] = useState([]);
  const [batchLoading, setBatchLoading] = useState(false);
  const [confirmDeleteOpen, setConfirmDeleteOpen] = useState(false);
  const [batchError, setBatchError] = useState("");
  const user = getUser();
  const canManage = user && GRANTS_MANAGEMENT_ROLES.includes(user.role);

  const load = useCallback(async () => {
    try {
      const params = { limit: 200 };
      if (statusFilter) params.status = statusFilter;
      if (categoryFilter) params.category_id = categoryFilter;
      if (search.trim()) params.search = search.trim();

      const [opps, cats, st] = await Promise.all([
        grantsApi.getOpportunities(params),
        grantsApi.getCategories({ include_inactive: true }),
        grantsApi.getStats(),
      ]);
      setOpportunities(opps.data);
      setCategories(cats.data);
      setStats(st.data);
      setSelected([]);
    } catch {}
    setLoading(false);
  }, [statusFilter, categoryFilter, search]);

  useEffect(() => { load(); }, [load]);

  const handleRetire = async (id) => {
    try {
      await grantsApi.retireOpportunity(id);
      load();
    } catch {}
  };

  const handleReactivate = async (id) => {
    try {
      await grantsApi.reactivateOpportunity(id);
      load();
    } catch {}
  };

  const allSelected = opportunities.length > 0 && selected.length === opportunities.length;
  const someSelected = selected.length > 0 && !allSelected;

  const toggleSelectAll = () => {
    setSelected(allSelected ? [] : opportunities.map((o) => o.id));
  };

  const toggleSelect = (id) => {
    setSelected((prev) =>
      prev.includes(id) ? prev.filter((x) => x !== id) : [...prev, id]
    );
  };

  const handleBatchRetire = async () => {
    if (!selected.length) return;
    setBatchLoading(true);
    setBatchError("");
    try {
      await grantsApi.batchRetireOpportunities(selected);
      load();
    } catch (e) {
      setBatchError(e.response?.data?.detail || "Batch retire failed");
    }
    setBatchLoading(false);
  };

  const handleBatchDelete = async () => {
    if (!selected.length) return;
    setBatchLoading(true);
    setBatchError("");
    try {
      await grantsApi.batchDeleteOpportunities(selected);
      setConfirmDeleteOpen(false);
      load();
    } catch (e) {
      setBatchError(e.response?.data?.detail || "Batch delete failed");
    }
    setBatchLoading(false);
  };

  const filteredCategories = categories.filter((c) =>
    !search || `${c.name} ${c.description || ""}`.toLowerCase().includes(search.toLowerCase())
  );

  return (
    <Layout>
      <Box sx={{ display: "flex", justifyContent: "space-between", alignItems: "flex-start", mb: 3, flexWrap: "wrap", gap: 1 }}>
        <Box>
          <Typography variant="h5" sx={{ fontWeight: 700 }}>Grants Management</Typography>
          <Typography variant="body2" color="text.secondary">
            Manage funding opportunities, categories, and batch imports
          </Typography>
        </Box>
        {canManage && (
          <Box sx={{ display: "flex", gap: 1, flexWrap: "wrap" }}>
            <Button variant="outlined" startIcon={<CategoryIcon />} onClick={() => setCategoryOpen(true)}>
              Add Category
            </Button>
            <Button variant="outlined" startIcon={<UploadFileIcon />} onClick={() => setImportOpen(true)}>
              Batch Upload
            </Button>
            <Button variant="contained" startIcon={<AddIcon />} onClick={() => setAddOpen(true)}>
              Add Opportunity
            </Button>
          </Box>
        )}
      </Box>

      <AddGrantDialog
        open={addOpen}
        onClose={() => setAddOpen(false)}
        onCreated={load}
        categories={categories.filter((c) => c.is_active)}
      />
      <AddGrantCategoryDialog
        open={categoryOpen}
        onClose={() => setCategoryOpen(false)}
        onCreated={load}
      />
      <GrantImportDialog
        open={importOpen}
        onClose={() => setImportOpen(false)}
        onImported={load}
        categories={categories.filter((c) => c.is_active)}
      />

      {stats && (
        <Box sx={{ display: "flex", flexWrap: "wrap", gap: 2, mb: 3 }}>
          {[
            ["Total Opportunities", stats.total_opportunities],
            ["Active", stats.active_opportunities],
            ["Retired", stats.retired_opportunities],
            ["Categories", stats.categories],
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
          <Tab label="Opportunities" />
          <Tab label="Categories" />
        </Tabs>

        <Box sx={{ p: 2, display: "flex", gap: 2, flexWrap: "wrap" }}>
          <TextField
            size="small"
            placeholder={tab === 0 ? "Search title, issuer, description…" : "Search categories…"}
            value={search}
            onChange={(e) => setSearch(e.target.value)}
            sx={{ maxWidth: 320 }}
            InputProps={{
              startAdornment: (
                <InputAdornment position="start"><SearchIcon fontSize="small" /></InputAdornment>
              ),
            }}
          />
          {tab === 0 && (
            <>
              <TextField
                select
                size="small"
                label="Status"
                value={statusFilter}
                onChange={(e) => setStatusFilter(e.target.value)}
                sx={{ minWidth: 140 }}
              >
                <MenuItem value="">All</MenuItem>
                <MenuItem value="active">Active</MenuItem>
                <MenuItem value="retired">Retired</MenuItem>
              </TextField>
              <TextField
                select
                size="small"
                label="Category"
                value={categoryFilter}
                onChange={(e) => setCategoryFilter(e.target.value)}
                sx={{ minWidth: 180 }}
              >
                <MenuItem value="">All categories</MenuItem>
                {categories.filter((c) => c.is_active).map((c) => (
                  <MenuItem key={c.id} value={c.id}>{c.name}</MenuItem>
                ))}
              </TextField>
              {canManage && selected.length > 0 && (
                <Box sx={{ display: "flex", alignItems: "center", gap: 1, ml: "auto" }}>
                  <Typography variant="body2" color="text.secondary">
                    {selected.length} selected
                  </Typography>
                  <Button
                    size="small"
                    variant="outlined"
                    startIcon={<ArchiveIcon />}
                    onClick={handleBatchRetire}
                    disabled={batchLoading}
                  >
                    Retire
                  </Button>
                  <Button
                    size="small"
                    variant="outlined"
                    color="error"
                    startIcon={<DeleteIcon />}
                    onClick={() => setConfirmDeleteOpen(true)}
                    disabled={batchLoading}
                  >
                    Delete
                  </Button>
                </Box>
              )}
            </>
          )}
        </Box>

        {batchError && tab === 0 && (
          <Box sx={{ px: 2, pb: 1 }}>
            <Alert severity="error" onClose={() => setBatchError("")}>{batchError}</Alert>
          </Box>
        )}

        <Dialog open={confirmDeleteOpen} onClose={() => setConfirmDeleteOpen(false)}>
          <DialogTitle>Delete selected opportunities?</DialogTitle>
          <DialogContent>
            <Typography variant="body2">
              This will permanently delete {selected.length} grant opportunit
              {selected.length === 1 ? "y" : "ies"}. This action cannot be undone.
            </Typography>
          </DialogContent>
          <DialogActions>
            <Button onClick={() => setConfirmDeleteOpen(false)}>Cancel</Button>
            <Button color="error" variant="contained" onClick={handleBatchDelete} disabled={batchLoading}>
              {batchLoading ? "Deleting…" : "Delete"}
            </Button>
          </DialogActions>
        </Dialog>

        {loading ? (
          <Box sx={{ display: "flex", justifyContent: "center", py: 6 }}>
            <CircularProgress />
          </Box>
        ) : tab === 0 ? (
          <Table size="small">
            <TableHead>
              <TableRow>
                {canManage && (
                  <TableCell padding="checkbox">
                    <Checkbox
                      indeterminate={someSelected}
                      checked={allSelected}
                      onChange={toggleSelectAll}
                    />
                  </TableCell>
                )}
                <TableCell>Opportunity Title</TableCell>
                <TableCell>Issued by</TableCell>
                <TableCell>Deadline</TableCell>
                <TableCell>Category</TableCell>
                <TableCell>Source</TableCell>
                <TableCell>Status</TableCell>
                {canManage && <TableCell align="right">Actions</TableCell>}
              </TableRow>
            </TableHead>
            <TableBody>
              {opportunities.length === 0 ? (
                <TableRow>
                  <TableCell colSpan={canManage ? 8 : 6} align="center" sx={{ py: 4, color: "text.secondary" }}>
                    No grant opportunities found
                  </TableCell>
                </TableRow>
              ) : opportunities.map((o) => (
                <TableRow
                  key={o.id}
                  hover
                  selected={selected.includes(o.id)}
                  sx={{ opacity: o.status === "retired" ? 0.7 : 1 }}
                >
                  {canManage && (
                    <TableCell padding="checkbox">
                      <Checkbox
                        checked={selected.includes(o.id)}
                        onChange={() => toggleSelect(o.id)}
                      />
                    </TableCell>
                  )}
                  <TableCell>
                    <Typography variant="body2" sx={{ fontWeight: 600 }}>{o.title}</Typography>
                    {o.description && (
                      <Typography variant="caption" color="text.secondary" sx={{ display: "block", maxWidth: 280 }}>
                        {o.description.length > 120 ? `${o.description.slice(0, 120)}…` : o.description}
                      </Typography>
                    )}
                  </TableCell>
                  <TableCell>{o.issued_by || "—"}</TableCell>
                  <TableCell sx={{ whiteSpace: "nowrap" }}>{o.application_deadline || "—"}</TableCell>
                  <TableCell>
                    {o.category_name ? (
                      <Chip label={o.category_name} size="small" variant="outlined" />
                    ) : "—"}
                  </TableCell>
                  <TableCell>
                    {o.source ? (
                      <Link href={o.source} target="_blank" rel="noopener" variant="body2">
                        View
                      </Link>
                    ) : "—"}
                  </TableCell>
                  <TableCell>
                    <Chip
                      label={o.status}
                      size="small"
                      color={STATUS_COLOR[o.status] || "default"}
                    />
                  </TableCell>
                  {canManage && (
                    <TableCell align="right">
                      {o.status === "active" ? (
                        <Tooltip title="Retire opportunity">
                          <IconButton size="small" onClick={() => handleRetire(o.id)}>
                            <ArchiveIcon fontSize="small" />
                          </IconButton>
                        </Tooltip>
                      ) : (
                        <Tooltip title="Reactivate opportunity">
                          <IconButton size="small" onClick={() => handleReactivate(o.id)}>
                            <UnarchiveIcon fontSize="small" />
                          </IconButton>
                        </Tooltip>
                      )}
                    </TableCell>
                  )}
                </TableRow>
              ))}
            </TableBody>
          </Table>
        ) : (
          <Table size="small">
            <TableHead>
              <TableRow>
                <TableCell>Category</TableCell>
                <TableCell>Description</TableCell>
                <TableCell align="center">Active Opportunities</TableCell>
                <TableCell>Status</TableCell>
              </TableRow>
            </TableHead>
            <TableBody>
              {filteredCategories.length === 0 ? (
                <TableRow>
                  <TableCell colSpan={4} align="center" sx={{ py: 4, color: "text.secondary" }}>
                    No categories yet — add one to organize opportunities
                  </TableCell>
                </TableRow>
              ) : filteredCategories.map((c) => (
                <TableRow key={c.id} hover>
                  <TableCell sx={{ fontWeight: 600 }}>{c.name}</TableCell>
                  <TableCell>{c.description || "—"}</TableCell>
                  <TableCell align="center">{c.opportunity_count}</TableCell>
                  <TableCell>
                    <Chip
                      label={c.is_active ? "active" : "inactive"}
                      size="small"
                      color={c.is_active ? "success" : "default"}
                    />
                  </TableCell>
                </TableRow>
              ))}
            </TableBody>
          </Table>
        )}
      </Paper>
    </Layout>
  );
}
