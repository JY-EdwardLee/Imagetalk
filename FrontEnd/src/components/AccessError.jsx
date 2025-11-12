import { Link, useNavigate } from 'react-router-dom';
import './AccessError.css';

export default function AccessError() {
  const navigate = useNavigate();
  return (
    <div className="error-page">
      <div className="error-page__blur-1" aria-hidden />
      <div className="error-page__blur-2" aria-hidden />
      <div className="error-page__center">
        <div className="error-page__error">
          <div className="error-page__title">잘못된 접근입니다</div>
          <div className="error-page__actions">
            <button
              onClick={() => (window.history.length > 1 ? navigate(-1) : navigate('/'))}
              className="btn"
              aria-label="go-back"
            >
              뒤로가기
            </button>
            <Link to="/" state={{ openSidebar: true }} className="btn" aria-label="go-home">
              홈으로
            </Link>
          </div>
        </div>
      </div>
    </div>
  );
}
