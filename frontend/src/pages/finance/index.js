import { useEffect, useState } from "react";
import {
  Box, Typography, Paper, Table, TableHead, TableRow, TableCell,
  TableBody, Chip, Tab, Tabs, LinearProgress, CircularProgress,
  IconButton, Tooltip, Dialog, DialogTitle, DialogContent, DialogActions,
  Button, TextField, MenuItem, Select, FormControl, InputLabel,
} from "@mui/material";
import AddIcon from "@mui/icons-material/Add";
import ReceiptIcon from "@mui/icons-material/Receipt";
import Layout from "../../components/Layout";
import { financeApi } from "../../lib/api";

const PAY_STATUS_COLOR = {
  paid: "success", partial: "warning", unpaid: "error", waived: "default",
};

const formatKES = (n) =>
  n != null ? `KES ${Number(n).toLocaleString("en-KE", { minimumFractionDigits: 0 })}` : "—";

export default function FinancePage() {
  const [tab, setTab] = useState(0);
  const [accounts, setAccounts] = useState([]);
  const [feeStructures, setFeeStructures] = useState([]);
  const [stats, setStats] = useState(null);
  const [loading, setLoading] = useState(true);
  const [txnDialog, setTxnDialog] = useState(null); // account object
  const [txnForm, setTxnForm] = useState({ amount: "", method: "mpesa", notes: "" });
  const [submitting, setSubmitting] = useState(false);
  const [txnHistory, setTxnHistory] = useState({});

  useEffect(() => {
    async function load() {
      try {
        const [a, f, s] = await Promise.all([
          financeApi.getAccounts(),
          financeApi.getFeeStructures(),
          financeApi.getStats(),
        ]);
        setAccounts(a.data);
        setFeeStructures(f.data);
        setStats(s.data);
      } catch {}
      setLoading(false);
    }
    load();
  }, []);

  async function openTxn(account) {
    setTxnDialog(account);
    if (!txnHistory[account.id]) {
      try {
        const { data } = await financeApi.getTransactions(account.id);
        setTxnHistory((prev) => ({ ...prev, [account.id]: data }));
      } catch {}
    }
  }

  async function submitTxn() {
    if (!txnDialog || !txnForm.amount) return;
    setSubmitting(true);
    try {
      await financeApi.addTransaction(txnDialog.id, {
        amount: parseFloat(txnForm.amount),
        payment_method: txnForm.method,
        notes: txnForm.notes,
      });
      const { data } = await financeApi.getAccounts();
      setAccounts(data);
      const { data: txns } = await financeApi.getTransactions(txnDialog.id);
      setTxnHistory((prev) => ({ ...prev, [txnDialog.id]: txns }));
      setTxnForm({ amount: "", method: "mpesa", notes: "" });
      setTxnDialog(null);
    } catch {}
    setSubmitting(false);
  }

  return (
    <Layout>
      <Box sx={{ mb: 3 }}>
        <Typography variant="h5" sx={{ fontWeight: 700 }}>Finance Management System</Typography>
        <Typography variant="body2" color="text.secondary">Fee structures, student accounts, and payment tracking (KES)</Typography>
      </Box>

      {stats && (
        <Box sx={{ display: "flex", flexWrap: "wrap", gap: 2, mb: 3 }}>
          {[
            ["Total Expected", formatKES(stats.total_expected)],
            ["Collected", formatKES(stats.total_collected)],
            ["Outstanding", formatKES(stats.total_outstanding)],
            ["Fully Paid", `${stats.fully_paid_count} students`],
          ].map(([label, val]) => (
            <Paper key={label} sx={{ p: 2, textAlign: "center", flex: "1 1 200px", minWidth: 160 }}>
              <Typography variant="h6" color="primary" sx={{ fontWeight: 800 }}>{val}</Typography>
              <Typography variant="body2" color="text.secondary">{label}</Typography>
            </Paper>
          ))}
        </Box>
      )}

      <Paper>
        <Tabs value={tab} onChange={(_, v) => setTab(v)} sx={{ borderBottom: 1, borderColor: "divider", px: 2 }}>
          <Tab label="Student Accounts" />
          <Tab label="Fee Structures" />
        </Tabs>

        {tab === 0 && (
          <Box>
            {loading ? (
              <Box sx={{ textAlign: "center", py: 4 }}><CircularProgress /></Box>
            ) : (
              <Table size="small">
                <TableHead>
                  <TableRow sx={{ background: "#1E6B3C" }}>
                    {["Student", "Institution", "Level", "Fee (KES)", "Paid (KES)", "Balance (KES)", "Status", "Finance Clearance", ""].map((h) => (
                      <TableCell key={h} sx={{ color: "#fff", fontWeight: 600, fontSize: 12 }}>{h}</TableCell>
                    ))}
                  </TableRow>
                </TableHead>
                <TableBody>
                  {accounts.map((a) => {
                    const pct = a.total_annual_fee > 0
                      ? Math.min(100, Math.round((a.total_paid / a.total_annual_fee) * 100))
                      : 0;
                    return (
                      <TableRow key={a.id} hover>
                        <TableCell sx={{ fontWeight: 500, fontSize: 12 }}>
                          {a.student_name || `Student #${a.student_id}`}
                        </TableCell>
                        <TableCell sx={{ fontSize: 11 }}>{a.institution_code || "—"}</TableCell>
                        <TableCell sx={{ fontSize: 11 }}>{(a.degree_level || "").toUpperCase()}</TableCell>
                        <TableCell sx={{ fontSize: 12 }}>{Number(a.total_annual_fee).toLocaleString()}</TableCell>
                        <TableCell sx={{ fontSize: 12 }}>
                          <Box>
                            <Typography variant="caption">{Number(a.total_paid).toLocaleString()}</Typography>
                            <LinearProgress variant="determinate" value={pct}
                              sx={{ height: 4, borderRadius: 2, mt: 0.3 }}
                              color={pct >= 100 ? "success" : pct > 50 ? "warning" : "error"} />
                          </Box>
                        </TableCell>
                        <TableCell sx={{ fontSize: 12, color: a.outstanding_balance > 0 ? "error.main" : "success.main", fontWeight: 600 }}>
                          {Number(a.outstanding_balance || 0).toLocaleString()}
                        </TableCell>
                        <TableCell>
                          <Chip
                            label={a.payment_status}
                            color={PAY_STATUS_COLOR[a.payment_status] || "default"}
                            size="small" sx={{ fontSize: 10, textTransform: "capitalize" }}
                          />
                        </TableCell>
                        <TableCell>
                          <Chip
                            label={a.finance_clearance ? "Cleared" : "Pending"}
                            color={a.finance_clearance ? "success" : "warning"}
                            size="small" sx={{ fontSize: 10 }}
                          />
                        </TableCell>
                        <TableCell>
                          <Tooltip title="Record Payment">
                            <IconButton size="small" onClick={() => openTxn(a)}>
                              <AddIcon fontSize="small" />
                            </IconButton>
                          </Tooltip>
                          <Tooltip title="View Transactions">
                            <IconButton size="small" onClick={() => openTxn(a)}>
                              <ReceiptIcon fontSize="small" />
                            </IconButton>
                          </Tooltip>
                        </TableCell>
                      </TableRow>
                    );
                  })}
                </TableBody>
              </Table>
            )}
          </Box>
        )}

        {tab === 1 && (
          <Box sx={{ p: 2 }}>
            <Table size="small">
              <TableHead>
                <TableRow sx={{ background: "#F0F4F8" }}>
                  {["Institution", "Programme", "Level", "Tuition (KES)", "Research (KES)", "Admin (KES)", "Total (KES)", "Academic Year"].map((h) => (
                    <TableCell key={h} sx={{ fontWeight: 600, fontSize: 11 }}>{h}</TableCell>
                  ))}
                </TableRow>
              </TableHead>
              <TableBody>
                {feeStructures.map((f) => (
                  <TableRow key={f.id} hover>
                    <TableCell sx={{ fontSize: 12 }}>{f.institution?.short_code || "—"}</TableCell>
                    <TableCell sx={{ fontSize: 12 }}>{f.programme_code || "All"}</TableCell>
                    <TableCell sx={{ fontSize: 12 }}>{(f.degree_level || "").toUpperCase()}</TableCell>
                    <TableCell sx={{ fontSize: 12 }}>{Number(f.tuition_fee).toLocaleString()}</TableCell>
                    <TableCell sx={{ fontSize: 12 }}>{Number(f.research_fee || 0).toLocaleString()}</TableCell>
                    <TableCell sx={{ fontSize: 12 }}>{Number(f.admin_fee || 0).toLocaleString()}</TableCell>
                    <TableCell sx={{ fontSize: 12, fontWeight: 700 }}>
                      {Number((f.tuition_fee || 0) + (f.research_fee || 0) + (f.admin_fee || 0)).toLocaleString()}
                    </TableCell>
                    <TableCell sx={{ fontSize: 12 }}>{f.academic_year}</TableCell>
                  </TableRow>
                ))}
              </TableBody>
            </Table>
          </Box>
        )}
      </Paper>

      {/* Transaction Dialog */}
      <Dialog open={Boolean(txnDialog)} onClose={() => setTxnDialog(null)} maxWidth="sm" fullWidth>
        <DialogTitle>
          Transactions — {txnDialog?.student_name}
        </DialogTitle>
        <DialogContent>
          {txnHistory[txnDialog?.id] && (
            <Table size="small" sx={{ mb: 2 }}>
              <TableHead>
                <TableRow sx={{ background: "#F0F4F8" }}>
                  {["Date", "Amount (KES)", "Method", "Reference", "Notes"].map((h) => (
                    <TableCell key={h} sx={{ fontWeight: 600, fontSize: 11 }}>{h}</TableCell>
                  ))}
                </TableRow>
              </TableHead>
              <TableBody>
                {txnHistory[txnDialog?.id].map((t) => (
                  <TableRow key={t.id}>
                    <TableCell sx={{ fontSize: 11 }}>{new Date(t.transaction_date).toLocaleDateString()}</TableCell>
                    <TableCell sx={{ fontSize: 11, fontWeight: 600 }}>{Number(t.amount).toLocaleString()}</TableCell>
                    <TableCell sx={{ fontSize: 11 }}>{t.payment_method}</TableCell>
                    <TableCell sx={{ fontSize: 10, fontFamily: "monospace" }}>{t.reference_number?.slice(0, 12)}…</TableCell>
                    <TableCell sx={{ fontSize: 11 }}>{t.notes || "—"}</TableCell>
                  </TableRow>
                ))}
              </TableBody>
            </Table>
          )}
          <Typography variant="subtitle2" sx={{ mt: 2, mb: 1 }}>Record New Payment</Typography>
          <Box sx={{ display: "flex", gap: 2, flexWrap: "wrap" }}>
            <TextField
              size="small" label="Amount (KES)" type="number"
              value={txnForm.amount} onChange={(e) => setTxnForm({ ...txnForm, amount: e.target.value })}
              sx={{ flex: 1, minWidth: 120 }}
            />
            <FormControl size="small" sx={{ flex: 1, minWidth: 130 }}>
              <InputLabel>Method</InputLabel>
              <Select value={txnForm.method} label="Method" onChange={(e) => setTxnForm({ ...txnForm, method: e.target.value })}>
                <MenuItem value="mpesa">M-Pesa</MenuItem>
                <MenuItem value="bank_transfer">Bank Transfer</MenuItem>
                <MenuItem value="card">Card</MenuItem>
                <MenuItem value="cash">Cash</MenuItem>
                <MenuItem value="scholarship">Scholarship</MenuItem>
              </Select>
            </FormControl>
            <TextField
              size="small" label="Notes" fullWidth
              value={txnForm.notes} onChange={(e) => setTxnForm({ ...txnForm, notes: e.target.value })}
            />
          </Box>
        </DialogContent>
        <DialogActions>
          <Button onClick={() => setTxnDialog(null)}>Cancel</Button>
          <Button variant="contained" onClick={submitTxn} disabled={submitting || !txnForm.amount}>
            {submitting ? <CircularProgress size={18} /> : "Record Payment"}
          </Button>
        </DialogActions>
      </Dialog>
    </Layout>
  );
}
