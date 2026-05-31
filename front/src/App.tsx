import { useEffect, useMemo, useState } from 'react'

type User = {
  id: number
  name: string
  email: string
  is_active: boolean
  created_at: string
  updated_at: string
}

type PaymentStatus = 'pending' | 'approved' | 'rejected' | 'refunded'

type Payment = {
  id: number
  user_id: number
  amount: string | number
  currency: string
  status: PaymentStatus
  description?: string | null
  created_at: string
  updated_at: string
}

type Health = { status: string }

type ApiError = { detail?: string | { msg?: string }[] | unknown }

type UserForm = {
  name: string
  email: string
  is_active: boolean
}

type PaymentForm = {
  user_id: string
  amount: string
  currency: string
  description: string
  status: PaymentStatus
}

const API_BASE = import.meta.env.VITE_API_BASE_URL?.replace(/\/$/, '') ?? ''
const POLL_MS = 15000

const emptyUserForm: UserForm = {
  name: '',
  email: '',
  is_active: true,
}

const emptyPaymentForm: PaymentForm = {
  user_id: '',
  amount: '',
  currency: 'BRL',
  description: '',
  status: 'pending',
}

function formatDateTime(value: string) {
  return new Intl.DateTimeFormat('en-US', {
    dateStyle: 'medium',
    timeStyle: 'short',
  }).format(new Date(value))
}

function formatMoney(amount: string | number, currency: string) {
  const numeric = typeof amount === 'number' ? amount : Number(amount)
  const valid = Number.isFinite(numeric) ? numeric : 0
  return new Intl.NumberFormat('en-US', {
    style: 'currency',
    currency,
  }).format(valid)
}

function statusLabel(status: PaymentStatus) {
  return status.charAt(0).toUpperCase() + status.slice(1)
}

function statusClass(status: PaymentStatus) {
  switch (status) {
    case 'approved':
      return 'badge badge-approved'
    case 'rejected':
      return 'badge badge-rejected'
    case 'refunded':
      return 'badge badge-refunded'
    default:
      return 'badge badge-pending'
  }
}

async function readError(response: Response) {
  try {
    const data = (await response.json()) as ApiError
    if (typeof data.detail === 'string') return data.detail
    if (Array.isArray(data.detail)) {
      return data.detail
        .map((item) => {
          if (item && typeof item === 'object' && 'msg' in item && typeof item.msg === 'string') {
            return item.msg
          }
          return JSON.stringify(item)
        })
        .join(', ')
    }
    return JSON.stringify(data.detail ?? 'Request failed')
  } catch {
    return response.statusText || 'Request failed'
  }
}

async function apiFetch<T>(path: string, init?: RequestInit): Promise<T> {
  if (!API_BASE) {
    throw new Error('Set VITE_API_BASE_URL in your environment file.')
  }

  const response = await fetch(`${API_BASE}${path}`, {
    headers: {
      'Content-Type': 'application/json',
      ...(init?.headers ?? {}),
    },
    ...init,
  })

  if (!response.ok) {
    throw new Error(await readError(response))
  }

  if (response.status === 204) {
    return undefined as T
  }

  return (await response.json()) as T
}

function SummaryCard({ title, value, hint }: { title: string; value: string | number; hint: string }) {
  return (
    <div className="card summary-card">
      <div className="summary-title">{title}</div>
      <div className="summary-value">{value}</div>
      <div className="summary-hint">{hint}</div>
    </div>
  )
}

function SectionTitle({ title, subtitle }: { title: string; subtitle: string }) {
  return (
    <div className="section-title">
      <div>
        <h2>{title}</h2>
        <p>{subtitle}</p>
      </div>
    </div>
  )
}

export default function App() {
  const [health, setHealth] = useState<Health | null>(null)
  const [users, setUsers] = useState<User[]>([])
  const [payments, setPayments] = useState<Payment[]>([])
  const [loading, setLoading] = useState(true)
  const [saving, setSaving] = useState(false)
  const [error, setError] = useState<string | null>(null)
  const [userForm, setUserForm] = useState<UserForm>(emptyUserForm)
  const [paymentForm, setPaymentForm] = useState<PaymentForm>(emptyPaymentForm)
  const [editingUserId, setEditingUserId] = useState<number | null>(null)
  const [editingPaymentId, setEditingPaymentId] = useState<number | null>(null)
  const [paymentStatusFilter, setPaymentStatusFilter] = useState<'all' | PaymentStatus>('all')
  const [paymentUserFilter, setPaymentUserFilter] = useState('')
  const [activeTab, setActiveTab] = useState<'overview' | 'users' | 'payments'>('overview')

  const filteredPayments = useMemo(() => {
    return payments.filter((payment) => {
      const statusMatches = paymentStatusFilter === 'all' || payment.status === paymentStatusFilter
      const userMatches = paymentUserFilter.trim()
        ? String(payment.user_id) === paymentUserFilter.trim()
        : true
      return statusMatches && userMatches
    })
  }, [payments, paymentStatusFilter, paymentUserFilter])

  const statusCounts = useMemo(() => {
    return payments.reduce<Record<PaymentStatus, number>>(
      (acc, payment) => {
        acc[payment.status] += 1
        return acc
      },
      { pending: 0, approved: 0, rejected: 0, refunded: 0 },
    )
  }, [payments])

  async function loadAll() {
    setLoading(true)
    setError(null)

    try {
      const [healthData, usersData, paymentsData] = await Promise.all([
        apiFetch<Health>('/health'),
        apiFetch<User[]>('/users?offset=0&limit=100'),
        apiFetch<Payment[]>('/payments?offset=0&limit=100'),
      ])

      setHealth(healthData)
      setUsers(usersData)
      setPayments(paymentsData)
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Unexpected error')
    } finally {
      setLoading(false)
    }
  }

  useEffect(() => {
    void loadAll()
    const timer = window.setInterval(() => {
      void apiFetch<Payment[]>('/payments?offset=0&limit=100')
        .then((data) => setPayments(data))
        .catch(() => undefined)
    }, POLL_MS)
    return () => window.clearInterval(timer)
  }, [])

  async function handleCreateOrUpdateUser(event: React.FormEvent) {
    event.preventDefault()
    setSaving(true)
    setError(null)

    try {
      const body = JSON.stringify(userForm)
      if (editingUserId) {
        await apiFetch<User>(`/users/${editingUserId}`, { method: 'PATCH', body })
      } else {
        await apiFetch<User>('/users', { method: 'POST', body })
      }
      setUserForm(emptyUserForm)
      setEditingUserId(null)
      await loadAll()
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Unexpected error')
    } finally {
      setSaving(false)
    }
  }

  async function handleCreateOrUpdatePayment(event: React.FormEvent) {
    event.preventDefault()
    setSaving(true)
    setError(null)

    try {
      const body = JSON.stringify({
        user_id: Number(paymentForm.user_id),
        amount: paymentForm.amount,
        currency: paymentForm.currency,
        description: paymentForm.description || null,
        status: paymentForm.status,
      })

      if (editingPaymentId) {
        await apiFetch<Payment>(`/payments/${editingPaymentId}`, {
          method: 'PATCH',
          body: JSON.stringify({
            amount: paymentForm.amount || undefined,
            currency: paymentForm.currency || undefined,
            status: paymentForm.status,
            description: paymentForm.description || null,
          }),
        })
      } else {
        await apiFetch<Payment>('/payments', { method: 'POST', body })
      }

      setPaymentForm(emptyPaymentForm)
      setEditingPaymentId(null)
      await loadAll()
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Unexpected error')
    } finally {
      setSaving(false)
    }
  }

  function startEditUser(user: User) {
    setActiveTab('users')
    setEditingUserId(user.id)
    setUserForm({
      name: user.name,
      email: user.email,
      is_active: user.is_active,
    })
  }

  function startEditPayment(payment: Payment) {
    setActiveTab('payments')
    setEditingPaymentId(payment.id)
    setPaymentForm({
      user_id: String(payment.user_id),
      amount: String(payment.amount),
      currency: payment.currency,
      description: payment.description ?? '',
      status: payment.status,
    })
  }

  async function deleteUser(userId: number) {
    if (!window.confirm('Delete this user?')) return
    setError(null)
    try {
      await apiFetch<void>(`/users/${userId}`, { method: 'DELETE' })
      await loadAll()
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Unexpected error')
    }
  }

  async function deletePayment(paymentId: number) {
    if (!window.confirm('Delete this payment?')) return
    setError(null)
    try {
      await apiFetch<void>(`/payments/${paymentId}`, { method: 'DELETE' })
      await loadAll()
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Unexpected error')
    }
  }

  async function quickUpdatePayment(payment: Payment, status: PaymentStatus) {
    setError(null)
    try {
      await apiFetch<Payment>(`/payments/${payment.id}`, {
        method: 'PATCH',
        body: JSON.stringify({ status }),
      })
      await loadAll()
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Unexpected error')
    }
  }

  return (
    <div className="app-shell">
      <header className="hero">
        <div>
          <div className="eyebrow">Payments platform admin panel</div>
          <h1>Simple React console for users, payments, and processing status.</h1>
          <p>
            Built to match the architecture behind your FastAPI + API Gateway + Lambda + DynamoDB + SQS flow.
          </p>
        </div>
        <div className="hero-meta card">
          <div><strong>API base</strong><span>{API_BASE || 'Not configured'}</span></div>
          <div><strong>Health</strong><span>{health?.status ?? 'unknown'}</span></div>
          <div><strong>Live refresh</strong><span>15s</span></div>
          <button className="button secondary" onClick={() => void loadAll()} disabled={loading}>
            {loading ? 'Loading...' : 'Refresh all'}
          </button>
        </div>
      </header>

      {error ? <div className="alert">{error}</div> : null}

      <section className="grid summary-grid">
        <SummaryCard title="Users" value={users.length} hint="Registered accounts" />
        <SummaryCard title="Payments" value={payments.length} hint="Recorded transactions" />
        <SummaryCard title="Pending" value={statusCounts.pending} hint="Queued or awaiting processing" />
        <SummaryCard title="Approved" value={statusCounts.approved} hint="Completed successfully" />
      </section>

      <nav className="tabs">
        {([
          ['overview', 'Overview'],
          ['users', 'Users'],
          ['payments', 'Payments'],
        ] as const).map(([key, label]) => (
          <button
            key={key}
            className={`tab ${activeTab === key ? 'active' : ''}`}
            onClick={() => setActiveTab(key)}
          >
            {label}
          </button>
        ))}
      </nav>

      {(activeTab === 'overview' || activeTab === 'users') && (
        <section className="layout-two-columns">
          <div className="card panel">
            <SectionTitle
              title={editingUserId ? 'Edit user' : 'Create user'}
              subtitle="Register users that will be linked to payments."
            />
            <form className="form-grid" onSubmit={handleCreateOrUpdateUser}>
              <label>
                Name
                <input
                  value={userForm.name}
                  onChange={(e) => setUserForm((prev) => ({ ...prev, name: e.target.value }))}
                  placeholder="Ana Souza"
                  required
                />
              </label>
              <label>
                Email
                <input
                  type="email"
                  value={userForm.email}
                  onChange={(e) => setUserForm((prev) => ({ ...prev, email: e.target.value }))}
                  placeholder="ana.souza@example.com"
                  required
                />
              </label>
              <label className="checkbox-row">
                <input
                  type="checkbox"
                  checked={userForm.is_active}
                  onChange={(e) => setUserForm((prev) => ({ ...prev, is_active: e.target.checked }))}
                />
                Active user
              </label>
              <div className="row-actions">
                <button className="button primary" type="submit" disabled={saving}>
                  {saving ? 'Saving...' : editingUserId ? 'Update user' : 'Create user'}
                </button>
                {editingUserId ? (
                  <button
                    className="button secondary"
                    type="button"
                    onClick={() => {
                      setEditingUserId(null)
                      setUserForm(emptyUserForm)
                    }}
                  >
                    Cancel edit
                  </button>
                ) : null}
              </div>
            </form>
          </div>

          <div className="card panel">
            <SectionTitle
              title="Registered users"
              subtitle="Use the list to demonstrate CRUD operations."
            />
            <div className="table-wrap">
              <table>
                <thead>
                  <tr>
                    <th>ID</th>
                    <th>Name</th>
                    <th>Email</th>
                    <th>Status</th>
                    <th>Actions</th>
                  </tr>
                </thead>
                <tbody>
                  {users.map((user) => (
                    <tr key={user.id}>
                      <td>{user.id}</td>
                      <td>{user.name}</td>
                      <td>{user.email}</td>
                      <td>
                        <span className={`badge ${user.is_active ? 'badge-approved' : 'badge-rejected'}`}>
                          {user.is_active ? 'Active' : 'Inactive'}
                        </span>
                      </td>
                      <td className="action-cell">
                        <button className="link-button" onClick={() => startEditUser(user)}>Edit</button>
                        <button className="link-button danger" onClick={() => void deleteUser(user.id)}>
                          Delete
                        </button>
                      </td>
                    </tr>
                  ))}
                  {!users.length ? (
                    <tr>
                      <td colSpan={5} className="empty-state">No users yet.</td>
                    </tr>
                  ) : null}
                </tbody>
              </table>
            </div>
          </div>
        </section>
      )}

      {activeTab === 'payments' && (
        <section className="layout-two-columns">
          <div className="card panel">
            <SectionTitle
              title={editingPaymentId ? 'Edit payment' : 'Create payment'}
              subtitle="Create a payment, then observe the status as the worker processes it."
            />
            <form className="form-grid" onSubmit={handleCreateOrUpdatePayment}>
              <label>
                User ID
                <input
                  list="user-options"
                  value={paymentForm.user_id}
                  onChange={(e) => setPaymentForm((prev) => ({ ...prev, user_id: e.target.value }))}
                  placeholder="1"
                  required
                />
                <datalist id="user-options">
                  {users.map((user) => (
                    <option key={user.id} value={user.id} label={`${user.name} (${user.email})`} />
                  ))}
                </datalist>
              </label>
              <label>
                Amount
                <input
                  value={paymentForm.amount}
                  onChange={(e) => setPaymentForm((prev) => ({ ...prev, amount: e.target.value }))}
                  placeholder="149.90"
                  required
                />
              </label>
              <label>
                Currency
                <input
                  value={paymentForm.currency}
                  onChange={(e) => setPaymentForm((prev) => ({ ...prev, currency: e.target.value.toUpperCase() }))}
                  placeholder="BRL"
                  maxLength={3}
                  required
                />
              </label>
              <label>
                Description
                <input
                  value={paymentForm.description}
                  onChange={(e) => setPaymentForm((prev) => ({ ...prev, description: e.target.value }))}
                  placeholder="Course material payment"
                />
              </label>
              <label>
                Initial status
                <select
                  value={paymentForm.status}
                  onChange={(e) => setPaymentForm((prev) => ({ ...prev, status: e.target.value as PaymentStatus }))}
                >
                  <option value="pending">Pending</option>
                  <option value="approved">Approved</option>
                  <option value="rejected">Rejected</option>
                  <option value="refunded">Refunded</option>
                </select>
              </label>
              <div className="row-actions">
                <button className="button primary" type="submit" disabled={saving}>
                  {saving ? 'Saving...' : editingPaymentId ? 'Update payment' : 'Create payment'}
                </button>
                {editingPaymentId ? (
                  <button
                    className="button secondary"
                    type="button"
                    onClick={() => {
                      setEditingPaymentId(null)
                      setPaymentForm(emptyPaymentForm)
                    }}
                  >
                    Cancel edit
                  </button>
                ) : null}
              </div>
            </form>
          </div>

          <div className="card panel">
            <SectionTitle
              title="Transactions"
              subtitle="Filter, update, and monitor the payment queue output."
            />
            <div className="filters">
              <label>
                Status
                <select
                  value={paymentStatusFilter}
                  onChange={(e) => setPaymentStatusFilter(e.target.value as 'all' | PaymentStatus)}
                >
                  <option value="all">All</option>
                  <option value="pending">Pending</option>
                  <option value="approved">Approved</option>
                  <option value="rejected">Rejected</option>
                  <option value="refunded">Refunded</option>
                </select>
              </label>
              <label>
                User ID
                <input
                  value={paymentUserFilter}
                  onChange={(e) => setPaymentUserFilter(e.target.value)}
                  placeholder="Optional"
                />
              </label>
            </div>

            <div className="table-wrap payments-table">
              <table>
                <thead>
                  <tr>
                    <th>ID</th>
                    <th>User</th>
                    <th>Amount</th>
                    <th>Status</th>
                    <th>Updated</th>
                    <th>Actions</th>
                  </tr>
                </thead>
                <tbody>
                  {filteredPayments.map((payment) => (
                    <tr key={payment.id}>
                      <td>{payment.id}</td>
                      <td>{payment.user_id}</td>
                      <td>{formatMoney(payment.amount, payment.currency)}</td>
                      <td>
                        <span className={statusClass(payment.status)}>{statusLabel(payment.status)}</span>
                      </td>
                      <td>{formatDateTime(payment.updated_at)}</td>
                      <td className="action-cell wrap">
                        <button className="link-button" onClick={() => startEditPayment(payment)}>Edit</button>
                        <button className="link-button" onClick={() => void quickUpdatePayment(payment, 'approved')}>
                          Approve
                        </button>
                        <button className="link-button" onClick={() => void quickUpdatePayment(payment, 'rejected')}>
                          Reject
                        </button>
                        <button className="link-button danger" onClick={() => void deletePayment(payment.id)}>
                          Delete
                        </button>
                      </td>
                    </tr>
                  ))}
                  {!filteredPayments.length ? (
                    <tr>
                      <td colSpan={6} className="empty-state">No payments for the current filters.</td>
                    </tr>
                  ) : null}
                </tbody>
              </table>
            </div>
          </div>
        </section>
      )}

      {activeTab === 'overview' && (
        <section className="card panel overview-panel">
          <SectionTitle
            title="Processing snapshot"
            subtitle="A compact view suitable for the professor's demo flow."
          />
          <div className="status-grid">
            {(['pending', 'approved', 'rejected', 'refunded'] as PaymentStatus[]).map((status) => (
              <div key={status} className="status-box">
                <span className={statusClass(status)}>{statusLabel(status)}</span>
                <strong>{statusCounts[status]}</strong>
              </div>
            ))}
          </div>
          <div className="table-wrap recent-payments">
            <table>
              <thead>
                <tr>
                  <th>Payment</th>
                  <th>User</th>
                  <th>Status</th>
                  <th>Created</th>
                </tr>
              </thead>
              <tbody>
                {[...payments]
                  .sort((a, b) => new Date(b.created_at).getTime() - new Date(a.created_at).getTime())
                  .slice(0, 5)
                  .map((payment) => (
                    <tr key={payment.id}>
                      <td>#{payment.id}</td>
                      <td>{payment.user_id}</td>
                      <td>
                        <span className={statusClass(payment.status)}>{statusLabel(payment.status)}</span>
                      </td>
                      <td>{formatDateTime(payment.created_at)}</td>
                    </tr>
                  ))}
                {!payments.length ? (
                  <tr>
                    <td colSpan={4} className="empty-state">No transactions yet.</td>
                  </tr>
                ) : null}
              </tbody>
            </table>
          </div>
        </section>
      )}
    </div>
  )
}
