import ChatBubbleAI from './ChatBubbleAI';
import { useState, useRef, useCallback } from 'react';

const AIModal = ({
   aiOpen,
   aiLoading,
   aiError,
   aiMessages,
   aiSelected,
   myUserId,
   profiles,
   friends,
   aiHasMore,
   aiIsLoadingMore,
   onLoadMore,
   onToggleSelectMsg,
   onClose,
   onSubmit,
   onOpenImage,
}) => {
   const [filterMode, setFilterMode] = useState('all');
   const bodyRef = useRef(null);

   const handleScroll = useCallback(() => {
      const el = bodyRef.current;
      if (!el) return;
      if (!aiHasMore || !onLoadMore || aiIsLoadingMore) return;

      if (el.scrollTop <= 80) {
         onLoadMore();
      }
   }, [aiHasMore, aiIsLoadingMore, onLoadMore]);

   const filteredMessages = filterMode === 'ai' ? aiMessages.filter(m => m?.is_schedule) : aiMessages;

   return (
      aiOpen && (
         <div
            style={{
               position: 'fixed',
               inset: 0,
               background: 'rgba(0,0,0,0.35)',
               display: 'flex',
               alignItems: 'center',
               justifyContent: 'center',
               zIndex: 2100,
            }}
            onClick={() => !aiLoading && onClose()}>
            <div
               style={{
                  width: 'min(45rem, 92vw)',
                  height: 'min(80vh, 37.5rem)',
                  background: '#fff',
                  borderRadius: 12,
                  boxShadow: '0 0.75rem 2.5rem rgba(0,0,0,0.25)',
                  overflow: 'hidden',
                  display: 'flex',
                  flexDirection: 'column',
               }}
               onClick={e => e.stopPropagation()}>
               {/* AI 모달 헤더 (채팅방 헤더 스타일 복사) */}
               <div
                  style={{
                     position: 'relative',
                     display: 'flex',
                     alignItems: 'center',
                     justifyContent: 'space-between',
                     gap: 12,
                     padding: '0.625rem 1rem',
                     background: '#fff',
                     borderBottom: '0.0625rem solid #eee',
                  }}>
                  <div
                     style={{
                        display: 'flex',
                        alignItems: 'center',
                        gap: 10,
                        minWidth: 0,
                     }}>
                     <div
                        style={{
                           width: 36,
                           height: 36,
                           borderRadius: '50%',
                           overflow: 'hidden',
                           background: '#4f46e5',
                           display: 'flex',
                           alignItems: 'center',
                           justifyContent: 'center',
                           color: '#fff',
                           fontWeight: 700,
                           fontSize: 16,
                        }}>
                        AI
                     </div>
                     <div
                        style={{
                           display: 'flex',
                           flexDirection: 'column',
                           minWidth: 0,
                        }}>
                        <div
                           style={{
                              fontWeight: 700,
                              fontSize: 14,
                              color: '#111',
                              whiteSpace: 'nowrap',
                              overflow: 'hidden',
                              textOverflow: 'ellipsis',
                           }}>
                           AI 일정 생성
                        </div>
                        <div
                           style={{
                              fontSize: 11,
                              color: '#6b7280',
                              whiteSpace: 'nowrap',
                              overflow: 'hidden',
                              textOverflow: 'ellipsis',
                           }}>
                           대화에서 일정 관련 메시지를 선택해 전송하세요.
                        </div>
                     </div>
                  </div>
                  <div
                     style={{
                        marginLeft: 'auto',
                        display: 'flex',
                        alignItems: 'center',
                        gap: 6,
                        fontSize: 11,
                     }}>
                     <button
                        type="button"
                        onClick={() => setFilterMode('all')}
                        style={{
                           padding: '0.25rem 0.5rem',
                           borderRadius: 999,
                           border: '0.0625rem solid #ddd',
                           background: filterMode === 'all' ? '#4f46e5' : '#ffffff',
                           color: filterMode === 'all' ? '#ffffff' : '#374151',
                           cursor: 'pointer',
                        }}>
                        전체
                     </button>
                     <button
                        type="button"
                        onClick={() => setFilterMode('ai')}
                        style={{
                           padding: '0.25rem 0.5rem',
                           borderRadius: 999,
                           border: '0.0625rem solid #ddd',
                           background: filterMode === 'ai' ? '#4f46e5' : '#ffffff',
                           color: filterMode === 'ai' ? '#ffffff' : '#374151',
                           cursor: 'pointer',
                        }}>
                        AI 추천
                     </button>
                  </div>
               </div>

               {/* AI 모달 본문 (채팅방 본문 스타일 복사) */}
               <div
                  ref={bodyRef}
                  onScroll={handleScroll}
                  style={{
                     flex: 1,
                     background: '#ffffff',
                     overflowY: 'auto',
                     padding: '1.125rem 1.25rem',
                  }}>
                  {aiLoading ? (
                     <div style={{ padding: 24, textAlign: 'center' }}>불러오는 중…</div>
                  ) : aiError ? (
                     <div style={{ padding: 24, color: '#d00', textAlign: 'center' }}>{aiError}</div>
                  ) : filteredMessages.length === 0 ? (
                     <div style={{ padding: 24, textAlign: 'center' }}>메시지가 없습니다.</div>
                  ) : (
                     <>
                        {/* 날짜 구분선 */}
                        <div
                           style={{
                              display: 'flex',
                              alignItems: 'center',
                              justifyContent: 'center',
                              margin: '0.875rem 0',
                              color: '#999',
                           }}>
                           <div
                              style={{
                                 flex: 1,
                                 height: '0.0625rem',
                                 background: 'rgba(0, 0, 0, 0.08)',
                              }}
                           />
                           <span
                              style={{
                                 margin: '0 0.625rem',
                                 fontSize: 12,
                                 color: '#777',
                                 background: 'rgba(255, 255, 255, 0.8)',
                                 padding: '0.125rem 0.625rem',
                                 borderRadius: '999rem',
                                 border: '0.0625rem solid rgba(0, 0, 0, 0.06)',
                              }}>
                              대화 내용
                           </span>
                           <div
                              style={{
                                 flex: 1,
                                 height: '0.0625rem',
                                 background: 'rgba(0, 0, 0, 0.08)',
                              }}
                           />
                        </div>

                        {/* 메시지 목록 */}
                        {aiIsLoadingMore && (
                           <div style={{ textAlign: 'center', padding: '0.5rem', color: '#666', fontSize: 12 }}>
                              이전 메시지를 불러오는 중...
                           </div>
                        )}
                        {filteredMessages.map(m => {
                           const isMine = Number(m.sender_id) === Number(myUserId);
                           const sid = Number(m.sender_id);
                           const prof =
                              m?.user || profiles?.[sid] || friends?.find?.(f => Number(f.user_id) === sid) || {};
                           const displayName = prof?.nickname || prof?.name || m.sender_name || `사용자 #${sid}`;
                           const avatar = prof?.profile_image || m.sender_avatar;

                           return (
                              <ChatBubbleAI
                                 key={m.message_id}
                                 message={m}
                                 isMine={isMine}
                                 name={displayName}
                                 avatarUrl={avatar}
                                 onImageClick={onOpenImage}
                                 isSelected={aiSelected.has(m.message_id)}
                                 onSelect={onToggleSelectMsg}
                              />
                           );
                        })}
                     </>
                  )}
               </div>

               {/* AI 모달 하단 (채팅방 필드 스타일 복사) */}
               <div
                  style={{
                     height: 53,
                     padding: 12,
                     background: '#fff',
                     borderTop: '0.0625rem solid #eee',
                     display: 'flex',
                     alignItems: 'center',
                     justifyContent: 'flex-end',
                     gap: 8,
                  }}>
                  <button
                     onClick={onClose}
                     disabled={aiLoading}
                     style={{
                        padding: '0.5rem 0.75rem',
                        borderRadius: 8,
                        border: '0.0625rem solid #ddd',
                        background: '#fff',
                        fontSize: 13,
                     }}>
                     취소
                  </button>
                  <button
                     onClick={onSubmit}
                     disabled={aiLoading}
                     style={{
                        padding: '0.5rem 0.75rem',
                        borderRadius: 8,
                        border: 'none',
                        background: '#4f46e5',
                        color: '#fff',
                        fontSize: 13,
                     }}>
                     {aiLoading ? '전송 중…' : '선택 전송'}
                  </button>
               </div>
            </div>
         </div>
      )
   );
};

export default AIModal;
