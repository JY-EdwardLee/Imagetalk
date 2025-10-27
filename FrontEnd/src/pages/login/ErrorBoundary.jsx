import React from "react";

class ErrorBoundary extends React.Component {
  constructor(props) {
    super(props);
    this.state = { hasError: false, error: null };
  }

  static getDerivedStateFromError(error) {
    return { hasError: true, error };
  }

  componentDidCatch(error, info) {
    // eslint-disable-next-line no-console
    console.error("ErrorBoundary caught: ", error, info);
  }

  render() {
    if (this.state.hasError) {
      return (
        <div style={{ padding: 16 }}>
          <h2 style={{ marginTop: 0 }}>문제가 발생했습니다.</h2>
          <p>페이지를 새로고침하거나, 다른 메뉴로 이동해 주세요.</p>
        </div>
      );
    }
    return this.props.children;
  }
}

export default ErrorBoundary;
