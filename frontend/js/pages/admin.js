import { API } from '../modules/api.js';
import { $, $$, escapeHtml, matchesQuery, getRoleArabic, getBadgeClass, getStatusArabic, getActionLabel, formatDateTime, exportProgressCsv, exportProgressPdf, reportOverviewHtml, showEmployeeModal, showEmployeeSkillsModal, showTemporaryPasswordModal, showCourseModal, showSkillModal, showDepartmentModal, showCourseDetails, initPage, empty } from '../modules/ui.js';

function evaluationInsightsHtml(report) {
  if (!report) return empty('تعذر تحميل تقرير مؤشرات التقييم');
  const model = report.model || {};
  const priorities = report.priority_counts || {};
  const source = model.training_source === 'organization_verified_outcomes'
    ? 'نتائج تدريب فعلية اعتمدها المدير'
    : 'بيانات صناعية تجريبية';
  const r2 = Number.isFinite(model.r2) ? model.r2.toFixed(3) : 'غير متاح';
  const mae = Number.isFinite(model.mae) ? model.mae.toFixed(2) : '—';
  const rmse = Number.isFinite(model.rmse) ? model.rmse.toFixed(2) : '—';
  const priorityLabels = { critical: 'حرجة', high: 'عالية', medium: 'متوسطة', low: 'منخفضة' };
  const prioritySummary = Object.entries(priorityLabels)
    .map(([key, label]) => `${label}: ${priorities[key] ?? 0}`)
    .join(' · ');
  const skillNeeds = report.top_skill_needs || [];
  const skillRows = skillNeeds.length ? skillNeeds.map((skill) => `
    <tr>
      <td>${escapeHtml(skill.skill_name)}</td>
      <td>${skill.affected_employees}</td>
      <td>${skill.average_gap}/5</td>
      <td>${skill.weighted_gap}</td>
    </tr>`).join('') : `<tr><td colspan="4">${empty('لا توجد فجوات مهارية مسجلة')}</td></tr>`;

  return `
    <div class="grid-2 mb-xl">
      <div class="notification-item"><strong>التغطية التقييمية</strong><div>${report.assessed_employee_count}/${report.employee_count} موظف (${report.assessment_coverage_percent}%)</div></div>
      <div class="notification-item"><strong>متوسط التقييم</strong><div>${report.average_assessment ?? '—'}/5 من ${report.assessment_count} تقييم</div></div>
      <div class="notification-item"><strong>الفجوات النشطة</strong><div>${report.skill_gap_count} فجوة لدى ${report.employees_with_gaps} موظف</div><small class="text-muted">${escapeHtml(prioritySummary)}</small></div>
      <div class="notification-item"><strong>متوسط التقييم الذاتي</strong><div>${report.assessment_types?.self?.average_score ?? '—'}/5 (${report.assessment_types?.self?.count ?? 0} تقييم)</div><small class="text-muted">تقييم المدير: ${report.assessment_types?.manager?.average_score ?? '—'}/5 (${report.assessment_types?.manager?.count ?? 0})</small></div>
    </div>
    <h4 class="text-title mb-sm">أكثر المهارات احتياجاً للتطوير</h4>
    <div class="table-wrap mb-xl">
      <table class="data-table">
        <thead><tr><th>المهارة</th><th>الموظفون المتأثرون</th><th>متوسط الفجوة</th><th>الفجوة الموزونة</th></tr></thead>
        <tbody>${skillRows}</tbody>
      </table>
    </div>
    <h4 class="text-title mb-sm">مؤشرات تقدير أثر التدريب (${escapeHtml(model.algorithm || 'النموذج')})</h4>
    <div class="grid-2 mb-md">
      <div class="notification-item"><strong>R²: ${r2}</strong><div class="text-body-sm text-muted">مقدار التباين الذي يفسره النموذج على بيانات الاختبار؛ ليس نسبة دقة لكل موظف.</div></div>
      <div class="notification-item"><strong>متوسط الخطأ المطلق MAE: ${mae}</strong><div class="text-body-sm text-muted">متوسط خطأ التوقع بوحدة درجات المهارة.</div></div>
      <div class="notification-item"><strong>RMSE: ${rmse}</strong><div class="text-body-sm text-muted">مقياس خطأ يعطي الأخطاء الكبيرة وزناً أكبر.</div></div>
      <div class="notification-item"><strong>مصدر التدريب</strong><div>${escapeHtml(source)}</div><small class="text-muted">عدد السجلات: ${model.training_samples ?? 0}</small></div>
    </div>
    <p class="text-body-sm text-muted">تفسير R² يتأثر بمصدر البيانات وحجمها. إذا كان المصدر تجريبياً، فالمقياس لا يثبت أداء النموذج على نتائج المؤسسة. أثر الدورة تقديري، واعتماد المدير هو ما يثبت اكتساب المهارة.</p>`;
}

export async function initAdminPage() {
  if (!await initPage()) return;
  const stats = await API.adminStats();
  $('#kpi-employees').textContent = stats.total_employees;
  $('#kpi-departments').textContent = stats.total_departments;
  $('#kpi-courses').textContent = stats.total_courses;
  $('#kpi-users').textContent = stats.total_users;

  const [dist, users, employees, courses, assessments, auditLogs, overview, evaluationInsights, changeRequests, resetRequests] = await Promise.all([
    API.deptDistribution(),
    API.users(),
    API.employees(),
    API.courses(),
    API.assessments(),
    API.auditLogs().catch(() => []),
    API.reportOverview(),
    API.evaluationInsights(),
    API.userChangeRequests(),
    API.passwordResetRequests(),
  ]);
  const employeesByUserId = new Map(employees.map((employee) => [employee.user_id, employee]));
  const userRows = users.map((user) => ({ ...user, employee: employeesByUserId.get(user.id) }));

  if ($('#admin-report-overview')) $('#admin-report-overview').innerHTML = reportOverviewHtml(overview);
  if ($('#admin-evaluation-insights')) $('#admin-evaluation-insights').innerHTML = evaluationInsightsHtml(evaluationInsights);
  $('#export-csv')?.addEventListener('click', exportProgressCsv);
  $('#export-pdf')?.addEventListener('click', exportProgressPdf);

  const ctx = document.getElementById('deptChart');
  if (ctx && window.Chart) {
    window.Chart.getChart(ctx)?.destroy();
    new window.Chart(ctx, {
      type: 'doughnut',
      data: {
        labels: dist.map((d) => d.department),
        datasets: [{
          data: dist.map((d) => d.count),
          backgroundColor: ['#1E4FCD', '#059669', '#6366F1', '#D97706', '#0EA5E9'],
          borderWidth: 0,
        }],
      },
      options: {
        plugins: { legend: { position: 'left', labels: { font: { family: 'IBM Plex Sans Arabic' } } } },
        cutout: '62%',
      },
    });
  }

  const renderUsers = () => {
    const q = $('#user-search')?.value || '';
    const role = $('#user-role-filter')?.value || '';
    const rows = userRows.filter((u) => matchesQuery(`${u.name} ${u.email}`, q) && (!role || u.role === role));
    $('#users-table').innerHTML = rows.length ? rows.map((u) => `
      <tr>
        <td>${escapeHtml(u.name)}</td>
        <td>${escapeHtml(u.email)}</td>
        <td><span class="badge badge-info">${getRoleArabic(u.role)}</span></td>
        <td><span class="badge ${u.is_active ? 'badge-success' : 'badge-danger'}">${u.is_active ? 'نشط' : 'معطّل'}</span></td>
        <td>${u.employee ? `<div class="inline-actions"><button class="btn btn-secondary btn-sm" type="button" data-edit-user="${u.id}">تعديل</button><button class="btn btn-ghost btn-sm" type="button" data-edit-skills="${u.id}">المهارات</button></div>` : '<span class="text-muted">لا يوجد ملف موظف</span>'}</td>
      </tr>`).join('') : `<tr><td colspan="5">${empty('لا يوجد مستخدمون مطابقون')}</td></tr>`;
  };
  const renderChangeRequests = (requests) => {
    const container = $('#user-change-requests');
    if (!container) return;
    container.innerHTML = requests.length ? requests.map((request) => {
      const fields = { name: 'الاسم', email: 'البريد الإلكتروني', position: 'المسمى الوظيفي', phone: 'الهاتف' };
      const changes = Object.entries(request.requested_changes || {})
        .map(([key, value]) => `${fields[key] || key}: ${value}`)
        .join(' · ');
      const status = { pending: 'بانتظار المراجعة', approved: 'تمت الموافقة', rejected: 'مرفوض' }[request.status] || request.status;
      return `<div class="notification-item">
        <div class="span-2">
          <strong>${escapeHtml(request.user_name)} — ${escapeHtml(status)}</strong>
          <div class="text-body-sm text-muted">${escapeHtml(changes)}</div>
          ${request.review_notes ? `<small class="text-muted">${escapeHtml(request.review_notes)}</small>` : ''}
          ${request.status === 'pending' ? `<div class="inline-actions mt-sm"><input class="form-input" placeholder="سبب الرفض (مطلوب عند الرفض)" data-review-notes="${request.id}"><button class="btn btn-success btn-sm" type="button" data-review-request="${request.id}" data-approved="true">موافقة</button><button class="btn btn-danger btn-sm" type="button" data-review-request="${request.id}" data-approved="false">رفض</button></div>` : ''}
        </div>
      </div>`;
    }).join('') : empty('لا توجد طلبات تعديل حالياً');
  };
  renderChangeRequests(changeRequests);
  $('#user-change-requests')?.addEventListener('click', async (event) => {
    const button = event.target.closest('[data-review-request]');
    if (!button) return;
    const requestId = Number(button.dataset.reviewRequest);
    const approved = button.dataset.approved === 'true';
    const notes = $(`[data-review-notes="${requestId}"]`)?.value.trim() || '';
    if (!approved && !notes) return showToast('اكتب سبب الرفض قبل المتابعة', 'error');
    try {
      await API.decideUserChangeRequest(requestId, approved, notes);
      showToast(approved ? 'تم اعتماد طلب التعديل' : 'تم رفض طلب التعديل');
      renderChangeRequests(await API.userChangeRequests());
    } catch (error) {
      showToast(error.message, 'error');
    }
  });
  const renderResetRequests = (requests) => {
    const container = $('#password-reset-requests');
    if (!container) return;
    container.innerHTML = requests.length ? requests.map((request) => {
      const status = { pending: 'بانتظار المراجعة', approved: 'تمت الموافقة', rejected: 'مرفوض' }[request.status] || request.status;
      return `<div class="notification-item">
        <div class="span-2">
          <strong>${escapeHtml(request.user_name)} — ${escapeHtml(getRoleArabic(request.user_role))}</strong>
          <div class="text-body-sm text-muted">${escapeHtml(request.user_email)} · ${escapeHtml(status)} · ${escapeHtml(formatDateTime(request.created_at))}</div>
          ${request.review_notes ? `<small class="text-muted">${escapeHtml(request.review_notes)}</small>` : ''}
          ${request.status === 'pending' ? `<div class="inline-actions mt-sm"><input class="form-input" placeholder="سبب الرفض (مطلوب عند الرفض)" data-reset-notes="${request.id}"><button class="btn btn-success btn-sm" type="button" data-review-reset="${request.id}" data-approved="true">موافقة وإصدار مؤقتة</button><button class="btn btn-danger btn-sm" type="button" data-review-reset="${request.id}" data-approved="false">رفض</button></div>` : ''}
        </div>
      </div>`;
    }).join('') : empty('لا توجد طلبات استعادة كلمة مرور');
  };
  renderResetRequests(resetRequests);
  $('#password-reset-requests')?.addEventListener('click', async (event) => {
    const button = event.target.closest('[data-review-reset]');
    if (!button) return;
    const requestId = Number(button.dataset.reviewReset);
    const approved = button.dataset.approved === 'true';
    const notes = $(`[data-reset-notes="${requestId}"]`)?.value.trim() || '';
    if (!approved && !notes) return showToast('اكتب سبب الرفض قبل المتابعة', 'error');
    if (approved && !window.confirm('ستصدر كلمة مرور مؤقتة وتظهر مرة واحدة. شاركها مع المستخدم خارج النظام. هل تريد المتابعة؟')) return;
    try {
      const result = await API.decidePasswordResetRequest(requestId, approved, notes);
      showToast(approved ? 'تم اعتماد الاستعادة وإصدار كلمة مؤقتة' : 'تم رفض طلب الاستعادة');
      renderResetRequests(await API.passwordResetRequests());
      if (approved && result.temporary_password) showTemporaryPasswordModal(result.user_email, result.temporary_password);
    } catch (error) {
      showToast(error.message, 'error');
    }
  });
  $('#add-employee-btn')?.addEventListener('click', () => showEmployeeModal(() => window.location.reload()));
  $('#users-table')?.addEventListener('click', (event) => {
    const button = event.target.closest('[data-edit-user]');
    const skillsButton = event.target.closest('[data-edit-skills]');
    if (button) {
      const user = userRows.find((row) => row.id === Number(button.dataset.editUser));
      if (user?.employee) showEmployeeModal(() => window.location.reload(), user.employee);
    } else if (skillsButton) {
      const user = userRows.find((row) => row.id === Number(skillsButton.dataset.editSkills));
      if (user?.employee) showEmployeeSkillsModal(user.employee);
    }
  });
  $('#add-course-btn')?.addEventListener('click', () => showCourseModal(() => window.location.reload()));
  $('#add-skill-btn')?.addEventListener('click', () => showSkillModal(() => window.location.reload()));
  $('#add-dept-btn')?.addEventListener('click', () => showDepartmentModal(() => window.location.reload()));
  const renderCourses = () => {
    const q = $('#course-search')?.value || '';
    const rows = courses.filter((c) => matchesQuery(`${c.title} ${c.skill_name} ${c.provider}`, q));
    $('#courses-table').innerHTML = rows.length ? rows.map((c) => `
      <tr>
        <td>${c.title}</td>
        <td>${c.skill_name || '—'}</td>
        <td>${c.level}/5</td>
        <td>${c.duration_hours} ساعة</td>
        <td>${c.provider || '—'}</td>
        <td><button class="btn btn-secondary btn-sm" data-course-details="${c.id}">تفاصيل</button></td>
      </tr>`).join('') : `<tr><td colspan="6">${empty('لا توجد دورات مطابقة')}</td></tr>`;
  };
  $('#user-search')?.addEventListener('input', renderUsers);
  $('#user-role-filter')?.addEventListener('change', renderUsers);
  $('#course-search')?.addEventListener('input', renderCourses);
  $('#courses-table')?.addEventListener('click', (ev) => {
    const btn = ev.target.closest('[data-course-details]');
    if (btn) showCourseDetails(btn.dataset.courseDetails, renderCourses);
  });
  renderUsers();
  renderCourses();

  const actBody = $('#activity-table');
  actBody.innerHTML = assessments.slice(0, 8).map((a) => `
    <tr>
      <td>${a.employee_name || '—'}</td>
      <td>${a.type === 'self' ? 'تقييم ذاتي' : 'تقييم مدير'}</td>
      <td>${a.assessment_date || '—'}</td>
      <td><span class="badge ${getBadgeClass(a.status)}">${getStatusArabic(a.status)}</span></td>
    </tr>`).join('') || empty('لا توجد أنشطة بعد');

  const auditBody = $('#audit-table');
  if (auditBody) {
    auditBody.innerHTML = auditLogs.length ? auditLogs.map((log) => `
      <tr>
        <td>${log.user_name || '—'}</td>
        <td><span class="badge badge-info">${getActionLabel(log.action)}</span></td>
        <td>${log.details || '—'}</td>
        <td>${formatDateTime(log.created_at)}</td>
      </tr>`).join('') : `<tr><td colspan="4">${empty('لا يوجد نشاط مسجّل بعد')}</td></tr>`;
  }
}
