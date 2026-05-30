import { useState } from 'react';

export default function RevokeVerifier({ onRunTests }) {
  const [results, setResults] = useState(null);
  const [loading, setLoading] = useState(false);

  const runTests = async () => {
    setLoading(true);
    try {
      const data = await onRunTests();
      setResults(data);
    } finally {
      setLoading(false);
    }
  };

  return (
    <div className="fade-in">
      <div className="section-title">🔒 DATABASE-LEVEL PROTECTION VERIFICATION</div>
      <p style={{ fontSize: '0.82rem', color: 'var(--text-secondary)', marginBottom: 16 }}>
        These tests attempt real UPDATE/DELETE operations against PostgreSQL. The database itself
        rejects them — this is <strong>not</strong> application-level filtering.
      </p>

      <button className="btn btn-danger" onClick={runTests} disabled={loading} style={{ marginBottom: 20 }}>
        {loading ? '⏳ Running Tests...' : '🧪 Run All REVOKE Tests'}
      </button>

      {results && (
        <div className="revoke-panel">
          {results.tests?.map((test, i) => (
            <div key={i} className={`revoke-test ${test.passed ? (test.test_number === 4 ? 'test-success' : 'test-pass') : 'test-fail'}`}>
              <div className="test-icon">
                {test.test_number === 4 ? (test.passed ? '✅' : '❌') : (test.passed ? '❌' : '⚠️')}
              </div>
              <div className="test-details">
                <div className="test-sql">{test.description}</div>
                <div className="test-result">{test.result}</div>
                <div className="test-protection">{test.protection}</div>
              </div>
            </div>
          ))}

          <div className={`alert ${results.all_passed ? 'alert-success' : 'alert-error'}`} style={{ marginTop: 8 }}>
            {results.all_passed
              ? '✅ All 4 tests passed — data integrity verified at PostgreSQL level'
              : '⚠️ Some tests failed — check REVOKE configuration'}
          </div>
        </div>
      )}

      {!results && !loading && (
        <div className="empty-state">
          Click "Run All REVOKE Tests" to verify database-level protection.<br/>
          Tests will attempt UPDATE, DELETE, and TRUNCATE operations.
        </div>
      )}
    </div>
  );
}
