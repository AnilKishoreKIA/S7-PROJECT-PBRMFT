import { useEffect, useState } from "react";
import { getReport } from "../services/reportService";
import styles from "./Reports.module.css";

function formatCount(value) {
  return Number(value || 0).toLocaleString();
}

function Reports() {
  const [report, setReport] = useState(null);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState("");

  useEffect(() => {
    let active = true;

    async function loadReport() {
      setLoading(true);
      setError("");

      try {
        const result = await getReport();
        if (!active) return;
        setReport(result);
      } catch (err) {
        if (!active) return;
        setError(err?.message || "Unable to load report.");
      } finally {
        if (!active) return;
        setLoading(false);
      }
    }

    loadReport();

    return () => {
      active = false;
    };
  }, []);

  if (loading) {
    return <div className={styles.reportsShell}>Loading report...</div>;
  }

  if (error) {
    return <div className={styles.reportsShell}>Error loading report: {error}</div>;
  }

  if (!report) {
    return <div className={styles.reportsShell}>No report data available.</div>;
  }

  return (
    <div className={styles.reportsShell}>
      <h2>Reports</h2>
      <div className={styles.reportSummary}>
        <div className={styles.reportCard}>
          <strong>Users</strong>
          <span>{formatCount(report.users)}</span>
        </div>
        <div className={styles.reportCard}>
          <strong>Total Trades</strong>
          <span>{formatCount(report.trades?.total)}</span>
        </div>
        <div className={styles.reportCard}>
          <strong>Open Trades</strong>
          <span>{formatCount(report.trades?.open)}</span>
        </div>
        <div className={styles.reportCard}>
          <strong>Completed Trades</strong>
          <span>{formatCount(report.trades?.completed)}</span>
        </div>
      </div>

      <div className={styles.reportDetails}>
        <div className={styles.reportGroup}>
          <h3>Psychology</h3>
          <div className={styles.reportItem}>
            <span>Profiles</span>
            <strong>{formatCount(report.psychology?.profiles)}</strong>
          </div>
          <div className={styles.reportItem}>
            <span>Predictions</span>
            <strong>{formatCount(report.psychology?.predictions)}</strong>
          </div>
        </div>
      </div>
    </div>
  );
}

export default Reports;
