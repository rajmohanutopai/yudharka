import React, { useState } from 'react';
import { Link } from 'react-router-dom';
import { useAuthContext } from './AuthProvider';
import './Auth.css';

export const ForgotPassword: React.FC = () => {
  const [email, setEmail] = useState('');
  const [isLoading, setIsLoading] = useState(false);
  const [message, setMessage] = useState('');
  const [isSuccess, setIsSuccess] = useState(false);
  const { sendPasswordReset } = useAuthContext();

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    setIsLoading(true);
    setMessage('');
    setIsSuccess(false);
    
    try {
      await sendPasswordReset(email);
      setIsSuccess(true);
      setMessage('Password reset email sent! Check your inbox.');
      setEmail(''); // Clear the form
    } catch (err: any) {
      setMessage(err.message || 'Failed to send password reset email.');
    } finally {
      setIsLoading(false);
    }
  };

  return (
    <div className="auth-container">
      <div className="auth-card">
        <h1 className="auth-title">Reset Your Password</h1>
        
        <p style={{ textAlign: 'center', marginBottom: '2rem', color: '#666' }}>
          Enter your email address and we'll send you a link to reset your password.
        </p>
        
        {message && (
          <div className={isSuccess ? 'auth-success' : 'auth-error'}>
            {message}
          </div>
        )}
        
        {!isSuccess ? (
          <form onSubmit={handleSubmit} className="auth-form">
            <div className="form-group">
              <label htmlFor="email">Email Address</label>
              <input
                id="email"
                type="email"
                value={email}
                onChange={(e) => setEmail(e.target.value)}
                required
                autoComplete="email"
                placeholder="Enter your email"
              />
            </div>
            
            <button 
              type="submit" 
              className="auth-button primary"
              disabled={isLoading}
            >
              {isLoading ? 'Sending...' : 'Send Reset Email'}
            </button>
          </form>
        ) : (
          <div style={{ textAlign: 'center' }}>
            <p style={{ marginBottom: '1.5rem', color: '#666' }}>
              Please check your email for instructions on how to reset your password.
            </p>
            <Link to="/login" className="auth-button primary" style={{ textDecoration: 'none', display: 'inline-block' }}>
              Back to Sign In
            </Link>
          </div>
        )}
        
        <div className="auth-links">
          <Link to="/login" className="auth-link">
            Remember your password? Sign in
          </Link>
          <div className="auth-link-divider">•</div>
          <Link to="/signup" className="auth-link">
            Don't have an account? Sign up
          </Link>
        </div>
      </div>
    </div>
  );
};