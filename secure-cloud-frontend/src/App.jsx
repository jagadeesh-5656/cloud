import { useEffect, useState } from "react";
import "./App.css";

const API_URL = "http://192.168.137.2:5000/api";

// =========================
// FORMAT DATE/TIME (IST)
// =========================
function formatDateTime(value) {
  if (!value) return "N/A";

  // SQLite timestamps are UTC: 2026-11-26 17:26:30
  let dateString = String(value).trim().replace(" ", "T");

  // If the timestamp has no timezone, assume UTC
  const hasTimezone = /Z$|[+-]\d{2}:?\d{2}$/.test(dateString);

  if (!hasTimezone) {
    dateString += "Z";
  }

  const date = new Date(dateString);

  if (Number.isNaN(date.getTime())) {
    return value;
  }

  return date.toLocaleString("en-IN", {
    timeZone: "Asia/Kolkata",
    day: "2-digit",
    month: "2-digit",
    year: "numeric",
    hour: "2-digit",
    minute: "2-digit",
    second: "2-digit",
    hour12: true,
  });
}

function App() {
  const [token, setToken] = useState(
    localStorage.getItem("securevault_token")
  );

  const [username, setUsername] = useState(
    localStorage.getItem("securevault_username") || ""
  );

  const [authMode, setAuthMode] = useState("login");
  const [authUsername, setAuthUsername] = useState("");
  const [authPassword, setAuthPassword] = useState("");
  const [authEmail, setAuthEmail] = useState("");

  // OTP authentication
  const [otpStage, setOtpStage] = useState(false);
  const [otp, setOtp] = useState("");

  // Application states
  const [files, setFiles] = useState([]);
  const [dashboardStats, setDashboardStats] = useState(null);
  const [currentView, setCurrentView] = useState("dashboard");
  const [loading, setLoading] = useState(true);
  const [uploading, setUploading] = useState(false);
  const [authLoading, setAuthLoading] = useState(false);
  const [verifyingFileId, setVerifyingFileId] = useState(null);

  const [message, setMessage] = useState("");
  const [error, setError] = useState("");

  // =========================
  // FETCH USER FILES
  // =========================
  async function fetchFiles(currentToken = token) {
    if (!currentToken) {
      setFiles([]);
      setLoading(false);
      return;
    }

    try {
      setLoading(true);

      const response = await fetch(`${API_URL}/files/`, {
        headers: {
          Authorization: `Bearer ${currentToken}`,
        },
      });

      if (response.status === 401) {
        logout();
        throw new Error("Session expired. Please log in again.");
      }

      if (!response.ok) {
        throw new Error("Failed to fetch files.");
      }

      const data = await response.json();

      setFiles(data.files || []);
      setError("");
    } catch (err) {
      setError(err.message || "Cannot connect to Raspberry Pi.");
    } finally {
      setLoading(false);
    }
  }

  // =========================
  // FETCH DASHBOARD STATISTICS
  // =========================
  async function fetchDashboardStats(currentToken = token) {
    if (!currentToken) {
      setDashboardStats(null);
      return;
    }

    try {
      const response = await fetch(`${API_URL}/files/dashboard`, {
        headers: {
          Authorization: `Bearer ${currentToken}`,
        },
      });

      if (response.status === 401) {
        logout();
        throw new Error("Session expired. Please log in again.");
      }

      if (!response.ok) {
        throw new Error("Failed to fetch dashboard statistics.");
      }

      const data = await response.json();
      setDashboardStats(data);
    } catch (err) {
      console.error("Dashboard statistics error:", err);
    }
  }

  // =========================
  // INITIAL LOAD
  // =========================
  useEffect(() => {
    if (token) {
      fetchFiles(token);
      fetchDashboardStats(token);
    } else {
      setLoading(false);
    }
  }, []);

  // =========================
  // LOGIN / REGISTRATION
  // =========================
  async function handleAuth(event) {
    event.preventDefault();

    setAuthLoading(true);
    setError("");
    setMessage("");

    const endpoint =
      authMode === "login" ? "/auth/login" : "/auth/register";

    try {
      const response = await fetch(`${API_URL}${endpoint}`, {
        method: "POST",
        headers: {
          "Content-Type": "application/json",
        },
        body: JSON.stringify({
          username: authUsername.trim(),
          password: authPassword,
          ...(authMode === "register" && {
            email: authEmail.trim(),
          }),
        }),
      });

      const data = await response.json();

      if (!response.ok) {
        throw new Error(data.error || "Authentication failed.");
      }

      // Registration
      if (authMode === "register") {
        setMessage("Account created successfully. Please log in.");

        setAuthMode("login");
        setAuthEmail("");
        setAuthPassword("");

        return;
      }

      // Login requires OTP
      if (data.otp_required) {
        setOtpStage(true);
        setOtp("");

        setMessage("OTP sent to your registered email.");

        return;
      }
    } catch (err) {
      setError(err.message);
    } finally {
      setAuthLoading(false);
    }
  }

  // =========================
  // OTP VERIFICATION
  // =========================
  async function handleVerifyOtp(event) {
    event.preventDefault();

    setAuthLoading(true);
    setError("");
    setMessage("");

    try {
      const response = await fetch(`${API_URL}/auth/verify-otp`, {
        method: "POST",
        headers: {
          "Content-Type": "application/json",
        },
        body: JSON.stringify({
          username: authUsername.trim(),
          otp: otp.trim(),
        }),
      });

      const data = await response.json();

      if (!response.ok) {
        throw new Error(data.error || "OTP verification failed.");
      }

      localStorage.setItem("securevault_token", data.token);
      localStorage.setItem("securevault_username", data.username);

      setToken(data.token);
      setUsername(data.username);

      setAuthPassword("");
      setOtp("");
      setOtpStage(false);

      setFiles([]);
      setMessage("");
      setError("");

      await fetchFiles(data.token);
      await fetchDashboardStats(data.token);
    } catch (err) {
      setError(err.message);
    } finally {
      setAuthLoading(false);
    }
  }

  // =========================
  // BACK TO PASSWORD LOGIN
  // =========================
  function cancelOtp() {
    setOtpStage(false);
    setOtp("");
    setAuthPassword("");
    setMessage("");
    setError("");
  }

  // =========================
  // LOGOUT
  // =========================
  function logout() {
    localStorage.removeItem("securevault_token");
    localStorage.removeItem("securevault_username");

    setToken(null);
    setUsername("");
    setFiles([]);
    setDashboardStats(null);

    setMessage("");
    setError("");
    setLoading(false);

    setAuthMode("login");
    setOtpStage(false);
    setOtp("");
    setAuthPassword("");
    setAuthEmail("");
  }

  // =========================
  // UPLOAD FILE
  // =========================
  async function handleUpload(event) {
    const file = event.target.files[0];

    if (!file) return;

    setUploading(true);
    setMessage("");
    setError("");

    const formData = new FormData();
    formData.append("file", file);

    try {
      const response = await fetch(`${API_URL}/files/upload`, {
        method: "POST",
        headers: {
          Authorization: `Bearer ${token}`,
        },
        body: formData,
      });

      const data = await response.json();

      if (response.status === 401) {
        logout();
        throw new Error("Session expired. Please log in again.");
      }

      if (!response.ok) {
        throw new Error(data.error || "Upload failed.");
      }

      setMessage(
        `${file.name} uploaded successfully. Blockchain status: ${data.blockchain_status}`
      );

      await fetchFiles(token);
      await fetchDashboardStats(token);
    } catch (err) {
      setError(err.message);
    } finally {
      setUploading(false);
      event.target.value = "";
    }
  }

  // =========================
  // DOWNLOAD FILE
  // =========================
  async function handleDownload(fileId, filename) {
    setError("");
    setMessage("");

    try {
      const response = await fetch(
        `${API_URL}/files/download/${fileId}`,
        {
          headers: {
            Authorization: `Bearer ${token}`,
          },
        }
      );

      if (response.status === 401) {
        logout();
        throw new Error("Session expired. Please log in again.");
      }

      if (!response.ok) {
        const data = await response.json();

        throw new Error(
          data.error || "Download failed or integrity check failed."
        );
      }

      const blob = await response.blob();
      const downloadUrl = window.URL.createObjectURL(blob);

      const link = document.createElement("a");
      link.href = downloadUrl;
      link.download = filename;

      document.body.appendChild(link);
      link.click();
      link.remove();

      window.URL.revokeObjectURL(downloadUrl);

      setMessage(`${filename} downloaded successfully.`);

      await fetchDashboardStats(token);
    } catch (err) {
      setError(err.message);
    }
  }

  // =========================
  // VERIFY FILE INTEGRITY
  // =========================
  async function handleVerifyFile(fileId, file) {
    if (!file) return;

    setVerifyingFileId(fileId);
    setMessage("");
    setError("");

    const formData = new FormData();
    formData.append("file", file);

    try {
      const response = await fetch(`${API_URL}/files/verify/${fileId}`, {
        method: "POST",
        headers: {
          Authorization: `Bearer ${token}`,
        },
        body: formData,
      });

      const data = await response.json();

      if (response.status === 401) {
        logout();
        throw new Error("Session expired. Please log in again.");
      }

      if (!response.ok) {
        throw new Error(data.error || "Verification failed.");
      }

      if (data.integrity === true) {
        setMessage(`✅ ${data.message}`);
      } else {
        setError(`🚨 ${data.message}`);
      }

      console.log("Integrity verification result:", data);
    } catch (err) {
      setError(err.message || "Unable to verify file.");
    } finally {
      setVerifyingFileId(null);
    }
  }

  // =========================
  // FORMAT FILE SIZE
  // =========================
  function formatBytes(bytes) {
    if (bytes < 1024) return `${bytes} B`;

    if (bytes < 1024 * 1024) {
      return `${(bytes / 1024).toFixed(1)} KB`;
    }

    if (bytes < 1024 * 1024 * 1024) {
      return `${(bytes / (1024 * 1024)).toFixed(1)} MB`;
    }

    return `${(bytes / (1024 * 1024 * 1024)).toFixed(2)} GB`;
  }

  // =========================
  // AUTHENTICATION SCREEN
  // =========================
  if (!token) {
    return (
      <div className="auth-page">
        <div className="auth-card">

          <div className="auth-brand">
            <div className="brand-icon">🔐</div>

            <div>
              <h1>SecureVault</h1>
              <p>Private Cloud Storage</p>
            </div>
          </div>

          <h2>
            {otpStage
              ? "Verify your identity"
              : authMode === "login"
              ? "Welcome back"
              : "Create your account"}
          </h2>

          <p className="auth-description">
            {otpStage
              ? "Enter the 6-digit verification code sent to your registered email."
              : authMode === "login"
              ? "Log in to access your encrypted files."
              : "Create an account for your private storage."}
          </p>

          {/* OTP FORM */}
          {otpStage ? (
            <form onSubmit={handleVerifyOtp} className="auth-form">
              <label>
                Username
                <input
                  type="text"
                  value={authUsername}
                  disabled
                />
              </label>

              <label>
                Email Verification Code
                <input
                  type="text"
                  placeholder="Enter 6-digit OTP"
                  value={otp}
                  onChange={(e) =>
                    setOtp(
                      e.target.value.replace(/\D/g, "").slice(0, 6)
                    )
                  }
                  inputMode="numeric"
                  autoComplete="one-time-code"
                  maxLength={6}
                  required
                />
              </label>

              <button
                type="submit"
                className="auth-submit"
                disabled={authLoading || otp.length !== 6}
              >
                {authLoading
                  ? "Verifying..."
                  : "Verify OTP & Log In"}
              </button>

              <button
                type="button"
                className="auth-submit"
                onClick={cancelOtp}
                disabled={authLoading}
                style={{
                  background: "transparent",
                  color: "inherit",
                  border: "1px solid currentColor",
                  marginTop: "10px",
                }}
              >
                Back to Login
              </button>
            </form>
          ) : (
            <form onSubmit={handleAuth} className="auth-form">
              <label>
                Username
                <input
                  type="text"
                  placeholder="Enter username"
                  value={authUsername}
                  onChange={(e) => setAuthUsername(e.target.value)}
                  minLength={3}
                  required
                  autoComplete="username"
                />
              </label>

              {authMode === "register" && (
                <label>
                  Email Address
                  <input
                    type="email"
                    placeholder="Enter your email address"
                    value={authEmail}
                    onChange={(e) => setAuthEmail(e.target.value)}
                    required
                    autoComplete="email"
                  />
                </label>
              )}

              <label>
                Password
                <input
                  type="password"
                  placeholder="Enter password"
                  value={authPassword}
                  onChange={(e) => setAuthPassword(e.target.value)}
                  minLength={8}
                  required
                  autoComplete={
                    authMode === "login"
                      ? "current-password"
                      : "new-password"
                  }
                />
              </label>

              <button
                type="submit"
                className="auth-submit"
                disabled={authLoading}
              >
                {authLoading
                  ? "Please wait..."
                  : authMode === "login"
                  ? "Log In"
                  : "Create Account"}
              </button>
            </form>
          )}

          {message && (
            <div className="success-message">
              {message}
            </div>
          )}

          {error && (
            <div className="error-message">
              {error}
            </div>
          )}

          {!otpStage && (
            <div className="auth-switch">
              {authMode === "login" ? (
                <>
                  Don't have an account?{" "}
                  <button
                    onClick={() => {
                      setAuthMode("register");
                      setMessage("");
                      setError("");
                      setAuthEmail("");
                    }}
                  >
                    Register
                  </button>
                </>
              ) : (
                <>
                  Already have an account?{" "}
                  <button
                    onClick={() => {
                      setAuthMode("login");
                      setMessage("");
                      setError("");
                      setAuthEmail("");
                    }}
                  >
                    Log in
                  </button>
                </>
              )}
            </div>
          )}

          <div className="auth-footer">
            Raspberry Pi · AES Encryption · Blockchain Integrity
          </div>
        </div>
      </div>
    );
  }

  // =========================
  // SECUREVAULT DASHBOARD
  // =========================
  return (
    <div className="app">

      {/* SIDEBAR */}
      <aside className="sidebar">
        <div className="brand">
          <div className="brand-icon">🔐</div>

          <div>
            <h2>SecureVault</h2>
            <p>Private Cloud Storage</p>
          </div>
        </div>

        <nav>
          <div
            className={`nav-item ${
              currentView === "dashboard" ? "active" : ""
            }`}
            role="button"
            tabIndex={0}
            onClick={() => setCurrentView("dashboard")}
            onKeyDown={(e) =>
              e.key === "Enter" && setCurrentView("dashboard")
            }
          >
            ▦ Dashboard
          </div>

          <div
            className={`nav-item ${
              currentView === "files" ? "active" : ""
            }`}
            role="button"
            tabIndex={0}
            onClick={() => setCurrentView("files")}
            onKeyDown={(e) =>
              e.key === "Enter" && setCurrentView("files")
            }
          >
            ▤ My Files
          </div>
        </nav>

        <div className="sidebar-bottom">
          <div className="server-status">
            <span className="status-dot"></span>
            Raspberry Pi Server
            <small>Connected locally</small>
          </div>

          <div className="user-panel">
            <div className="user-avatar">
              {username.charAt(0).toUpperCase()}
            </div>

            <div className="user-info">
              <strong>{username}</strong>
              <small>Logged in</small>
            </div>

            <button className="logout-button" onClick={logout}>
              Logout
            </button>
          </div>
        </div>
      </aside>

      {/* MAIN CONTENT */}
      <main className="main-content">

        {/* TOPBAR */}
        <header className="topbar">
          <div>
            <h1>
              {currentView === "dashboard"
                ? "Dashboard"
                : "My Files"}
            </h1>

            <p>
              {currentView === "dashboard"
                ? "Your personal encrypted storage"
                : "Your securely stored files"}
            </p>
          </div>

          <button
            className="refresh-button"
            onClick={() => {
              fetchFiles(token);
              fetchDashboardStats(token);
            }}
          >
            ↻ Refresh
          </button>
        </header>

        {/* =========================
            DASHBOARD
        ========================= */}
        {currentView === "dashboard" && (
          <>
            {/* WELCOME */}
            <section className="welcome-card">
              <div>
                <span className="eyebrow">PRIVATE STORAGE</span>

                <h2>Your files. Your hardware. Your control.</h2>

                <p>
                  Files are encrypted before being stored on your
                  Raspberry Pi external drive.
                </p>
              </div>

              <div className="welcome-icon">🔒</div>
            </section>

            {/* STATISTICS */}
            <section className="stats">
              <div className="stat-card">
                <span className="stat-label">Stored Files</span>
                <h2>
                  {dashboardStats?.total_files ?? files.length}
                </h2>
                <span className="stat-description">
                  Files in your storage
                </span>
              </div>

              <div className="stat-card">
                <span className="stat-label">Storage Used</span>
                <h2>
                  {formatBytes(
                    dashboardStats?.total_storage ??
                      files.reduce(
                        (total, file) => total + file.file_size,
                        0
                      )
                  )}
                </h2>
                <span className="stat-description">
                  Total original file size
                </span>
              </div>

              <div className="stat-card">
                <span className="stat-label">Total Downloads</span>
                <h2>
                  {dashboardStats?.total_downloads ?? 0}
                </h2>
                <span className="stat-description">
                  Successful verified downloads
                </span>
              </div>

              <div className="stat-card">
                <span className="stat-label">Security</span>
                <h2 className="security-text">
                  AES + SHA-256
                </h2>
                <span className="stat-description">
                  Encryption and integrity
                </span>
              </div>
            </section>

            {/* UPLOAD */}
            <section className="upload-section">
              <div className="section-heading">
                <h2>Upload Files</h2>

                <p>
                  Files are encrypted and stored on your external HDD.
                </p>
              </div>

              <label className="upload-box">
                <div className="upload-icon">↑</div>

                <h3>
                  {uploading
                    ? "Uploading..."
                    : "Choose a file to upload"}
                </h3>

                <p>
                  Click below to select a file from your computer
                </p>

                <span className="upload-button">
                  {uploading
                    ? "Please wait..."
                    : "Select File"}
                </span>

                <input
                  type="file"
                  onChange={handleUpload}
                  disabled={uploading}
                  hidden
                />
              </label>

              {message && (
                <div className="success-message">
                  {message}
                </div>
              )}

              {error && (
                <div className="error-message">
                  {error}
                </div>
              )}
            </section>

            {/* RECENT ACTIVITY */}
            <section className="files-section dashboard-activity">
              <div className="section-heading files-heading">
                <div>
                  <h2>Recent Activity</h2>
                  <p>Latest uploads and successful downloads</p>
                </div>
              </div>

              <div className="activity-columns">

                {/* RECENT UPLOADS */}
                <div className="activity-panel">
                  <h3>Recent Uploads</h3>

                  {!dashboardStats?.recent_uploads?.length ? (
                    <p className="empty-state">
                      No recent uploads.
                    </p>
                  ) : (
                    <div className="file-list">
                      {dashboardStats.recent_uploads.map((item) => (
                        <div
                          className="file-row activity-row"
                          key={`upload-${item.id}`}
                        >
                          <div className="file-icon">↑</div>

                          <div className="file-details">
                            <h3>{item.original_filename}</h3>

                            <p>
                              {formatBytes(item.file_size)} · Uploaded{" "}
                              {formatDateTime(item.uploaded_at)}
                            </p>
                          </div>
                        </div>
                      ))}
                    </div>
                  )}
                </div>

                {/* RECENT DOWNLOADS */}
                <div className="activity-panel">
                  <h3>Recent Downloads</h3>

                  {!dashboardStats?.recent_downloads?.length ? (
                    <p className="empty-state">
                      No downloads yet.
                    </p>
                  ) : (
                    <div className="file-list">
                      {dashboardStats.recent_downloads.map((item) => (
                        <div
                          className="file-row activity-row"
                          key={`download-${item.id}`}
                        >
                          <div className="file-icon">↓</div>

                          <div className="file-details">
                            <h3>{item.original_filename}</h3>

                            <p>
                              Downloaded{" "}
                              {formatDateTime(item.downloaded_at)}
                            </p>
                          </div>
                        </div>
                      ))}
                    </div>
                  )}
                </div>
              </div>
            </section>
          </>
        )}

        {/* =========================
            MY FILES
        ========================= */}
        {currentView === "files" && (
          <section className="files-section">
            <div className="section-heading files-heading">
              <div>
                <h2>Your Files</h2>

                <p>
                  Files stored securely on your Raspberry Pi
                </p>
              </div>

              <span className="file-count">
                {files.length} files
              </span>
            </div>

            {message && (
              <div className="success-message">
                {message}
              </div>
            )}

            {error && (
              <div className="error-message">
                {error}
              </div>
            )}

            {loading ? (
              <div className="empty-state">
                Loading files...
              </div>
            ) : files.length === 0 ? (
              <div className="empty-state">
                No files uploaded yet.
              </div>
            ) : (
              <div className="file-list">
                {files.map((file) => (
                  <div className="file-row" key={file.id}>
                    <div className="file-icon">📄</div>

                    <div className="file-details">
                      <h3>{file.original_filename}</h3>

                      <p>
                        {formatBytes(file.file_size)} ·{" "}
                        {formatDateTime(file.uploaded_at)}
                      </p>
                    </div>

                    <div className="file-security">
                      <span>🔒 Encrypted</span>

                      <span>
                        Integrity checked on download
                      </span>
                    </div>

                    <div className="file-actions" style={{ display: "flex", gap: "8px", flexWrap: "wrap" }}>
                      <button
                        className="download-button"
                        onClick={() =>
                          handleDownload(
                            file.id,
                            file.original_filename
                          )
                        }
                      >
                        ↓ Download
                      </button>

                      <input
                        type="file"
                        id={`verify-file-${file.id}`}
                        hidden
                        onChange={(e) => {
                          handleVerifyFile(file.id, e.target.files[0]);
                          e.target.value = "";
                        }}
                      />

                      <button
                        className="verify-button"
                        style={{ padding: "10px 14px", borderRadius: "8px", border: "1px solid #16a34a", background: "#16a34a", color: "white", cursor: "pointer" }}
                        onClick={() =>
                          document.getElementById(`verify-file-${file.id}`).click()
                        }
                        disabled={verifyingFileId === file.id}
                      >
                        {verifyingFileId === file.id
                          ? "Verifying..."
                          : "🛡 Verify Integrity"}
                      </button>
                    </div>
                  </div>
                ))}
              </div>
            )}
          </section>
        )}

        {/* FOOTER */}
        <footer>
          <span>
            SecureVault · Raspberry Pi Private Storage
          </span>

          <span>
            Encryption · Integrity Verification
          </span>
        </footer>
      </main>
    </div>
  );
}

export default App;