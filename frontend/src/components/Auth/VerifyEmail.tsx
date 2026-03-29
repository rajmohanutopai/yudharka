import React, { useState } from 'react';
import { useNavigate } from 'react-router-dom';
import { useAuthContext } from './AuthProvider';
import './Auth.css';

export const VerifyEmail: React.FC = () => {
  const [isResending, setIsResending] = useState(false);
  const [message, setMessage] = useState('');
  const { user, sendVerificationEmail, signOut } = useAuthContext();
  const navigate = useNavigate();

  const handleResendEmail = async () => {
    setIsResending(true);
    setMessage('');
    
    try {
      await sendVerificationEmail();
      setMessage('Verification email sent! Please check your inbox.');
    } catch (err: any) {
      setMessage(err.message || 'Failed to send verification email.');
    } finally {
      setIsResending(false);
    }
  };

  const handleSignOut = async () => {
    await signOut();
    navigate('/login');
  };

  // If user is already verified, redirect to home
  if (user?.emailVerified) {
    navigate('/');
    return null;
  }

  return (
    <div className="auth-container">
      <div className="auth-card">
        <h1 className="auth-title">Verify Your Email</h1>
        
        <div style={{ textAlign: 'center', marginBottom: '2rem' }}>
          <p style={{ marginBottom: '1rem' }}>
            We've sent a verification email to:
          </p>
          <p style={{ fontWeight: 'bold', marginBottom: '1.5rem' }}>
            {user?.email}
          </p>
          <p style={{ color: '#666', fontSize: '0.875rem' }}>
            Please check your inbox and click the verification link to activate your account.
          </p>
        </div>

        {message && (
          <div className={message.includes('sent') ? 'auth-success' : 'auth-error'}>
            {message}
          </div>
        )}
        
        <div style={{ display: 'flex', flexDirection: 'column', gap: '1rem' }}>
          <button
            onClick={handleResendEmail}
            className="auth-button primary"
            disabled={isResending}
          >
            {isResending ? 'Sending...' : 'Resend Verification Email'}
          </button>
          
          <button
            onClick={() => window.location.reload()}
            className="auth-button"
            style={{ backgroundColor: '#f5f5f5', color: '#333' }}
          >
            I've Verified My Email
          </button>
          
          <button
            onClick={handleSignOut}
            className="auth-button"
            style={{ backgroundColor: 'transparent', color: '#666', textDecoration: 'underline' }}
          >
            Sign Out
          </button>
        </div>
        
        <div style={{ marginTop: '2rem', padding: '1rem', backgroundColor: '#f5f5f5', borderRadius: '4px' }}>
          <p style={{ fontSize: '0.875rem', color: '#666', marginBottom: '0.5rem' }}>
            <strong>Didn't receive the email?</strong>
          </p>
          <ul style={{ fontSize: '0.875rem', color: '#666', marginLeft: '1.5rem', marginTop: '0.5rem' }}>
            <li>Check your spam folder</li>
            <li>Verify {user?.email} is correct</li>
            <li>Wait a few minutes and try resending</li>
          </ul>
        </div>
      </div>
    </div>
  );
};