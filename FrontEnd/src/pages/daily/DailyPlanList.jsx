// 하루 일정 리스트
import { useState } from 'react';
import { useChatStore } from '../../store/chatStore';
import { useUserStore } from '../../store/userStore';
import DailyPlan from './DailyPlan';
import PlanAddButton from './PlanAddButton';
import PlanCreateModal from './PlanCreateModal';
import PlanDetailModal from './PlanDetailModal';
import './DailyPlanList.css';
import { createSchedule, updateSchedule, deleteSchedule } from '../../apis/scheduleApi';

const formatHeader = date => {
   try {
      const y = date.getFullYear();
      const m = String(date.getMonth() + 1).padStart(2, '0');
      const d = String(date.getDate()).padStart(2, '0');
      return `${y}-${m}-${d}`;
   } catch {
      return '';
   }
};

const DailyPlanList = ({ date, items = [], projectId = null, participants = [], myUserId }) => {
   const storeUserId = useUserStore(s => s.me?.user_id);
   const effectiveMyUserId = storeUserId ?? myUserId;
   const [open, setOpen] = useState(false);
   const [detailOpen, setDetailOpen] = useState(false);
   const [editOpen, setEditOpen] = useState(false);
   const [selected, setSelected] = useState(null);
   const addPlan = useChatStore(s => s.addPlan);
   const updatePlan = useChatStore(s => s.updatePlan);
   const removePlan = useChatStore(s => s.removePlan);

   const handleSubmit = async ({ name, startDate, startTime, endDate, endTime, assigned_to, description, color }) => {
      // 기본값 처리: 날짜가 비어 있으면 현재 선택된 date를 사용
      const fmt = d => {
         if (!(d instanceof Date)) return d || '';
         const y = d.getFullYear();
         const m = String(d.getMonth() + 1).padStart(2, '0');
         const dd = String(d.getDate()).padStart(2, '0');
         return `${y}-${m}-${dd}`;
      };
      const start = startDate || fmt(date);
      const end = endDate || start;
      // user_id는 '생성자'로 고정: 항상 내 id 사용 (필수)
      const selectedUserId = Number(effectiveMyUserId);
      if (!Number.isInteger(selectedUserId)) {
         alert('사용자 정보를 불러오지 못했습니다. 잠시 후 다시 시도해 주세요.');
         return;
      }

      const payload = {
         name: name?.trim() || '새 일정',
         start,
         end,
         time: startTime || undefined,
         description: description || '',
         color: color || undefined,
         project_id: projectId ?? null,
         assigned_to: Array.isArray(assigned_to) ? assigned_to : effectiveMyUserId ? [effectiveMyUserId] : undefined,
         user_id: selectedUserId,
      };
      // user_id 필수 검증
      if (!Number.isInteger(payload.user_id)) {
         console.error('create validation failed: invalid user_id', {
            effectiveMyUserId,
            assigned_to,
            selectedUserId,
            projectId,
         });
         alert('담당자 정보를 확인할 수 없습니다.');
         return;
      }
      try {
         const toIso = (d, t) => {
            const iso = new Date(`${d}${t ? `T${t}` : 'T00:00:00'}`).toISOString();
            return iso;
         };
         console.debug('createSchedule: payload (pre-request)', { payload, selectedUserId, projectId });
         const req = {
            name: payload.name,
            description: payload.description,
            start_date: toIso(start, startTime),
            end_date: toIso(end, endTime || startTime),
            color: payload.color || '#de6969',
            user_id: selectedUserId,
         };
         if (projectId) req.project_id = projectId;
         if (!Number.isInteger(req.user_id)) {
            alert('사용자 정보를 불러오지 못했습니다.');
            return;
         }
         await createSchedule(req);
         addPlan(payload);
         setOpen(false);
      } catch (e) {
         alert(e?.message || '일정 생성 실패');
         // 실패 시에는 로컬에 추가하지 않고 모달을 유지하여 재시도 가능하게 둡니다.
      }
   };

   const handleEditSubmit = async ({ id, name, startDate, startTime, endDate, assigned_to, description, color }) => {
      if (!id && !selected) return;
      const fmt = d =>
         d instanceof Date
            ? `${d.getFullYear()}-${String(d.getMonth() + 1).padStart(2, '0')}-${String(d.getDate()).padStart(2, '0')}`
            : d || '';
      const start = startDate || selected?.start || fmt(date);
      const end = endDate || start;
      // user_id는 '생성자'로 고정: 수정 시에는 기존 생성자 id를 유지 (필수)
      const selectedUserId = Number.isInteger(Number(selected?.user_id))
         ? Number(selected.user_id)
         : Number(effectiveMyUserId);
      if (!Number.isInteger(selectedUserId)) {
         alert('사용자 정보를 불러오지 못했습니다. 잠시 후 다시 시도해 주세요.');
         return;
      }

      const patch = {
         name: name?.trim() || selected?.name || '일정',
         start,
         end,
         time: startTime ?? selected?.time,
         description: description ?? selected?.description,
         color: color ?? selected?.color,
         assigned_to: Array.isArray(assigned_to) ? assigned_to : selected?.assigned_to,
         user_id: selectedUserId,
      };
      if (!Number.isInteger(patch.user_id)) {
         alert('담당자 정보를 확인할 수 없습니다.');
         return;
      }

      try {
         const toIso = (d, t) => {
            const iso = new Date(`${d}${t ? `T${t}` : 'T00:00:00'}`).toISOString();
            return iso;
         };
         const backendId = selected?.schedule_id ?? selected?.id_backend;
         console.debug('updateSchedule: payload (pre-request)', { patch, selectedUserId, backendId });
         if (backendId != null) {
            const req = {
               name: patch.name,
               description: patch.description,
               start_date: toIso(start, startTime ?? selected?.time),
               end_date: toIso(end, startTime ?? selected?.time),
               color: patch.color || '#de6969',
               user_id: selectedUserId,
            };
            if (selected?.project_id) req.project_id = selected.project_id;
            if (!Number.isInteger(req.user_id)) {
               alert('담당자 정보를 확인할 수 없습니다.');
               return;
            }
            await updateSchedule(backendId, req);
         }
         updatePlan(id || selected.id, patch);
         setEditOpen(false);
         setDetailOpen(false);
      } catch (e) {
         alert(e?.message || '일정 수정 실패');
      }
   };

   return (
      <div className="daily-list">
         <div className="daily-list__header">{formatHeader(date)} 일정</div>
         <div className="daily-list__items">
            {items.map(p => (
               <DailyPlan
                  key={p.id}
                  plan={p}
                  onClick={pl => {
                     setSelected(pl);
                     setDetailOpen(true);
                  }}
               />
            ))}
         </div>
         <PlanAddButton onClick={() => setOpen(true)} />
         {open && (
            <PlanCreateModal
               isOpen={open}
               onClose={() => setOpen(false)}
               onSubmit={handleSubmit}
               participants={participants}
               myUserId={effectiveMyUserId}
               projectId={projectId}
            />
         )}
         {detailOpen && (
            <PlanDetailModal
               isOpen={detailOpen}
               plan={selected}
               onClose={() => setDetailOpen(false)}
               onEdit={() => setEditOpen(true)}
               onDelete={async () => {
                  if (!selected) return;
                  const ok = window.confirm(`'${selected.name || selected.title || '일정'}'을 삭제할까요?`);
                  if (!ok) return;
                  try {
                     const backendId = selected?.schedule_id ?? selected?.id_backend;
                     if (backendId != null) {
                        await deleteSchedule(backendId);
                     }
                     removePlan(selected.id);
                     setDetailOpen(false);
                  } catch (e) {
                     alert(e?.message || '일정 삭제 실패');
                  }
               }}
            />
         )}
         {editOpen && selected && (
            <PlanCreateModal
               isOpen={editOpen}
               onClose={() => setEditOpen(false)}
               onSubmit={handleEditSubmit}
               participants={participants}
               myUserId={effectiveMyUserId}
               initial={selected}
               submitLabel="수정하기"
               projectId={projectId}
            />
         )}
      </div>
   );
};

export default DailyPlanList;
