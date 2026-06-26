import React from 'react'
import ReactDOM from 'react-dom/client'
import { BrowserRouter, Routes, Route } from 'react-router-dom'
import { DiagnosticPage } from './pages/DiagnosticPage'
import { LoginPage } from './pages/LoginPage'
import { ResponsableDashboard } from './pages/ResponsableDashboard'
import { AdminDashboard } from './pages/AdminDashboard'
import './styles.css'

ReactDOM.createRoot(document.getElementById('root')!).render(
  <React.StrictMode>
    <BrowserRouter>
      <Routes>
        <Route path="/" element={<DiagnosticPage />} />
        <Route path="/login" element={<LoginPage />} />
        <Route path="/dashboard" element={<ResponsableDashboard />} />
        <Route path="/admin" element={<AdminDashboard />} />
      </Routes>
    </BrowserRouter>
  </React.StrictMode>
)
