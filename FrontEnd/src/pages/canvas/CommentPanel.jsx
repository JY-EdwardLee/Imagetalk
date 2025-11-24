import React, { useState, useRef, useEffect } from 'react';

export default function CommentPanel({
   thread,
   position,
   onAddComment,
   onClose,
   onDelete,
   onDeleteComment,
   onUpdateComment,
   currentUserId,
}) {
   const [commentText, setCommentText] = useState('');
   const [editingCommentId, setEditingCommentId] = useState(null);
   const [editText, setEditText] = useState('');
   const [openMenuId, setOpenMenuId] = useState(null);
   const [menuPosition, setMenuPosition] = useState({ x: 0, y: 0 });
   const [openThreadMenu, setOpenThreadMenu] = useState(false);
   const inputRef = useRef(null);
   const panelRef = useRef(null);

   useEffect(() => {
      if (inputRef.current) {
         inputRef.current.focus();
      }
   }, []);

   const handleSubmit = e => {
      e.preventDefault();
      if (commentText.trim()) {
         onAddComment(thread.id, commentText.trim());
         setCommentText('');
      }
   };

   const isMyThread = (() => {
      if (!thread) return false;
      const uid = Number(currentUserId);
      if (!Number.isFinite(uid)) return false;
      if (typeof thread.creator_id !== 'undefined' && thread.creator_id !== null) {
         return Number(thread.creator_id) === uid;
      }
      const first = Array.isArray(thread.comments) && thread.comments.length > 0 ? thread.comments[0] : null;
      if (first && typeof first.creator_id !== 'undefined' && first.creator_id !== null) {
         return Number(first.creator_id) === uid;
      }
      return false;
   })();

   const formatDate = dateString => {
      const date = new Date(dateString);
      const now = new Date();
      const diff = now - date;
      const minutes = Math.floor(diff / 60000);
      const hours = Math.floor(diff / 3600000);
      const days = Math.floor(diff / 86400000);

      if (minutes < 1) return '방금 전';
      if (minutes < 60) return `${minutes}분 전`;
      if (hours < 24) return `${hours}시간 전`;
      if (days < 7) return `${days}일 전`;
      return date.toLocaleDateString('ko-KR');
   };

   return (
      <div
         ref={panelRef}
         style={{
            position: 'fixed',
            left: Math.max(10, Math.min(position.x, window.innerWidth - Math.min(330, window.innerWidth - 20))),
            top: Math.max(10, Math.min(position.y, window.innerHeight - 200)),
            width: 'min(320px, calc(100vw - 20px))',
            maxHeight: 'min(500px, calc(100vh - 20px))',
            backgroundColor: '#fff',
            borderRadius: 12,
            boxShadow: '0 8px 24px rgba(0,0,0,0.15)',
            display: 'flex',
            flexDirection: 'column',
            zIndex: 2000,
            overflow: 'hidden',
         }}
         onClick={e => e.stopPropagation()}>
         {/* Header */}
         <div
            style={{
               padding: '12px 16px',
               borderBottom: '1px solid #e5e7eb',
               display: 'flex',
               justifyContent: 'space-between',
               alignItems: 'center',
               backgroundColor: '#f9fafb',
            }}>
            <div style={{ display: 'flex', alignItems: 'center', gap: 8 }}>
               <span style={{ fontSize: 14, fontWeight: 600, color: '#111827' }}>댓글 스레드</span>
               <span
                  style={{
                     fontSize: 11,
                     color: '#6b7280',
                     backgroundColor: '#e5e7eb',
                     padding: '2px 6px',
                     borderRadius: 4,
                  }}>
                  {thread.comments.length}
               </span>
            </div>
            <div style={{ display: 'flex', gap: 4, alignItems: 'center' }}>
               {/* 스레드 케밥 메뉴 (내 스레드일 때만 표시) */}
               {isMyThread && (
                  <div style={{ position: 'relative' }}>
                     <button
                        onClick={() => setOpenThreadMenu(!openThreadMenu)}
                        style={{
                           background: 'none',
                           border: 'none',
                           cursor: 'pointer',
                           padding: '4px 8px',
                           fontSize: 16,
                           color: '#6b7280',
                           lineHeight: 1,
                        }}>
                        ⋮
                     </button>
                     {openThreadMenu && (
                        <div
                           style={{
                              position: 'absolute',
                              right: 0,
                              top: '100%',
                              backgroundColor: '#fff',
                              border: '1px solid #e5e7eb',
                              borderRadius: 6,
                              boxShadow: '0 4px 12px rgba(0,0,0,0.1)',
                              zIndex: 10,
                              minWidth: 120,
                           }}>
                           <button
                              onClick={() => {
                                 onDelete(thread.id);
                                 setOpenThreadMenu(false);
                              }}
                              style={{
                                 width: '100%',
                                 padding: '8px 12px',
                                 border: 'none',
                                 background: 'none',
                                 textAlign: 'left',
                                 cursor: 'pointer',
                                 fontSize: 13,
                                 color: '#ef4444',
                              }}
                              onMouseEnter={e => (e.target.style.backgroundColor = '#fef2f2')}
                              onMouseLeave={e => (e.target.style.backgroundColor = 'transparent')}>
                              스레드 삭제
                           </button>
                        </div>
                     )}
                  </div>
               )}
               <button
                  onClick={onClose}
                  style={{
                     width: 24,
                     height: 24,
                     display: 'flex',
                     alignItems: 'center',
                     justifyContent: 'center',
                     border: 'none',
                     borderRadius: 6,
                     backgroundColor: 'transparent',
                     color: '#6b7280',
                     cursor: 'pointer',
                     fontSize: 18,
                  }}>
                  ×
               </button>
            </div>
         </div>

         {/* Comments List */}
         <div
            style={{
               flex: '1 1 auto',
               overflowY: 'auto',
               padding: 16,
               maxHeight: 'min(300px, calc(100vh - 500px))',
               minHeight: 0,
            }}>
            {thread.comments.length === 0 ? (
               <div
                  style={{
                     textAlign: 'center',
                     color: '#9ca3af',
                     fontSize: 13,
                     padding: '20px 0',
                  }}>
                  첫 댓글을 작성해보세요
               </div>
            ) : (
               <div style={{ display: 'flex', flexDirection: 'column', gap: 12 }}>
                  {thread.comments.map(comment => (
                     <div
                        key={comment.id}
                        style={{
                           padding: 12,
                           backgroundColor: '#f9fafb',
                           borderRadius: 8,
                           position: 'relative',
                        }}>
                        <div
                           style={{
                              display: 'flex',
                              justifyContent: 'space-between',
                              marginBottom: 6,
                              alignItems: 'center',
                           }}>
                           <div style={{ display: 'flex', gap: 8, alignItems: 'center' }}>
                              {/* 프로필 이미지 */}
                              {comment.profile_image ? (
                                 <img
                                    src={comment.profile_image}
                                    alt={comment.author}
                                    style={{
                                       width: 24,
                                       height: 24,
                                       borderRadius: '50%',
                                       objectFit: 'cover',
                                    }}
                                 />
                              ) : (
                                 <div
                                    style={{
                                       width: 24,
                                       height: 24,
                                       borderRadius: '50%',
                                       backgroundColor: '#e5e7eb',
                                       display: 'flex',
                                       alignItems: 'center',
                                       justifyContent: 'center',
                                       fontSize: 10,
                                       color: '#6b7280',
                                    }}>
                                    {comment.author?.charAt(0)?.toUpperCase() || 'U'}
                                 </div>
                              )}
                              <span
                                 style={{
                                    fontSize: 12,
                                    fontWeight: 600,
                                    color: '#374151',
                                 }}>
                                 {comment.author}
                              </span>
                              <span style={{ fontSize: 11, color: '#9ca3af' }}>
                                 {formatDate(comment.timestamp || comment.createdAt)}
                              </span>
                           </div>
                           {/* 케밥 메뉴 (내 댓글일 때만 표시) */}
                           {comment.creator_id != null &&
                              currentUserId != null &&
                              Number(comment.creator_id) === Number(currentUserId) && (
                                 <button
                                    onClick={e => {
                                       e.stopPropagation();
                                       const rect = e.currentTarget.getBoundingClientRect();
                                       const menuHeight = 100; // 예상 메뉴 높이
                                       const spaceBelow = window.innerHeight - rect.bottom;
                                       const spaceAbove = rect.top;

                                       // 아래 공간이 부족하면 위에 표시
                                       const shouldShowAbove = spaceBelow < menuHeight && spaceAbove > spaceBelow;
                                       const y = shouldShowAbove ? rect.top - menuHeight - 4 : rect.bottom + 4;

                                       setMenuPosition({ x: rect.left, y });
                                       setOpenMenuId(openMenuId === comment.id ? null : comment.id);
                                    }}
                                    style={{
                                       background: 'none',
                                       border: 'none',
                                       cursor: 'pointer',
                                       padding: '4px 8px',
                                       fontSize: 16,
                                       color: '#6b7280',
                                       lineHeight: 1,
                                    }}>
                                    ⋮
                                 </button>
                              )}
                        </div>
                        {editingCommentId === comment.id ? (
                           <div style={{ display: 'flex', flexDirection: 'column', gap: 8 }}>
                              <textarea
                                 value={editText}
                                 onChange={e => setEditText(e.target.value)}
                                 style={{
                                    width: '100%',
                                    minHeight: 60,
                                    padding: 8,
                                    border: '1px solid #d1d5db',
                                    borderRadius: 6,
                                    fontSize: 13,
                                    resize: 'none',
                                    fontFamily: 'inherit',
                                    outline: 'none',
                                    boxSizing: 'border-box',
                                 }}
                              />
                              <div
                                 style={{
                                    display: 'flex',
                                    gap: 4,
                                    justifyContent: 'flex-end',
                                 }}>
                                 <button
                                    onClick={() => {
                                       onUpdateComment(thread.id, comment.id, editText);
                                       setEditingCommentId(null);
                                    }}
                                    style={{
                                       padding: '4px 12px',
                                       border: 'none',
                                       borderRadius: 6,
                                       fontSize: 12,
                                       fontWeight: 500,
                                       backgroundColor: '#3b82f6',
                                       color: '#fff',
                                       cursor: 'pointer',
                                    }}>
                                    저장
                                 </button>
                                 <button
                                    onClick={() => setEditingCommentId(null)}
                                    style={{
                                       padding: '4px 12px',
                                       border: 'none',
                                       borderRadius: 6,
                                       fontSize: 12,
                                       fontWeight: 500,
                                       backgroundColor: '#f3f4f6',
                                       color: '#6b7280',
                                       cursor: 'pointer',
                                    }}>
                                    취소
                                 </button>
                              </div>
                           </div>
                        ) : (
                           <p
                              style={{
                                 margin: 0,
                                 fontSize: 13,
                                 color: '#1f2937',
                                 lineHeight: 1.5,
                                 wordBreak: 'break-word',
                                 whiteSpace: 'pre-wrap',
                              }}>
                              {(comment.content ?? comment.text ?? '').trim()}
                           </p>
                        )}
                     </div>
                  ))}
               </div>
            )}
         </div>

         {/* Input Form */}
         <form
            onSubmit={handleSubmit}
            style={{
               padding: 12,
               borderTop: '1px solid #e5e7eb',
               backgroundColor: '#fff',
            }}>
            <textarea
               ref={inputRef}
               value={commentText}
               onChange={e => setCommentText(e.target.value)}
               placeholder="댓글을 입력하세요..."
               style={{
                  width: '100%',
                  minHeight: 60,
                  maxHeight: 120,
                  padding: 8,
                  border: '1px solid #d1d5db',
                  borderRadius: 6,
                  fontSize: 13,
                  resize: 'none',
                  fontFamily: 'inherit',
                  outline: 'none',
                  boxSizing: 'border-box',
               }}
               onFocus={e => {
                  e.target.style.borderColor = '#3b82f6';
               }}
               onBlur={e => {
                  e.target.style.borderColor = '#d1d5db';
               }}
            />
            <div
               style={{
                  display: 'flex',
                  justifyContent: 'flex-end',
                  marginTop: 8,
               }}>
               <button
                  type="submit"
                  disabled={!commentText.trim()}
                  style={{
                     padding: '6px 16px',
                     fontSize: 12,
                     border: 'none',
                     borderRadius: 6,
                     backgroundColor: commentText.trim() ? '#3b82f6' : '#e5e7eb',
                     color: commentText.trim() ? '#fff' : '#9ca3af',
                     cursor: commentText.trim() ? 'pointer' : 'not-allowed',
                     fontWeight: 500,
                  }}>
                  댓글 작성
               </button>
            </div>
         </form>

         {/* 케밥 메뉴 드롭다운 (모달) */}
         {openMenuId &&
            (() => {
               const activeComment = thread.comments.find(c => c.id === openMenuId);
               if (!activeComment) return null;

               return (
                  <>
                     {/* 배경 오버레이 */}
                     <div
                        onClick={() => setOpenMenuId(null)}
                        style={{
                           position: 'fixed',
                           top: 0,
                           left: 0,
                           right: 0,
                           bottom: 0,
                           zIndex: 2001,
                        }}
                     />
                     {/* 드롭다운 메뉴 */}
                     <div
                        style={{
                           position: 'fixed',
                           left: menuPosition.x,
                           top: menuPosition.y,
                           backgroundColor: '#fff',
                           border: '1px solid #e5e7eb',
                           borderRadius: 8,
                           boxShadow: '0 8px 24px rgba(0,0,0,0.15)',
                           zIndex: 2002,
                           minWidth: 120,
                        }}>
                        <button
                           onClick={() => {
                              setEditingCommentId(activeComment.id);
                              setEditText(activeComment.content ?? activeComment.text ?? '');
                              setOpenMenuId(null);
                           }}
                           style={{
                              width: '100%',
                              padding: '12px 16px',
                              border: 'none',
                              background: 'none',
                              textAlign: 'left',
                              cursor: 'pointer',
                              fontSize: 14,
                              color: '#374151',
                              fontWeight: 500,
                           }}
                           onMouseEnter={e => (e.target.style.backgroundColor = '#f3f4f6')}
                           onMouseLeave={e => (e.target.style.backgroundColor = 'transparent')}>
                           수정
                        </button>
                        <button
                           onClick={() => {
                              onDeleteComment(thread.id, activeComment.id);
                              setOpenMenuId(null);
                           }}
                           style={{
                              width: '100%',
                              padding: '12px 16px',
                              border: 'none',
                              background: 'none',
                              textAlign: 'left',
                              cursor: 'pointer',
                              fontSize: 14,
                              color: '#ef4444',
                              fontWeight: 500,
                           }}
                           onMouseEnter={e => (e.target.style.backgroundColor = '#fef2f2')}
                           onMouseLeave={e => (e.target.style.backgroundColor = 'transparent')}>
                           삭제
                        </button>
                     </div>
                  </>
               );
            })()}
      </div>
   );
}
