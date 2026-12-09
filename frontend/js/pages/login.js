/**
 * Page module: Login and authentication.
 */
import { API } from '../modules/api.js';
import { Auth } from '../modules/auth.js';
import { $, $$ } from '../modules/ui.js';

const DEMO_ACCOUNTS = [
  ['أحمد علي', 'admin@alofuq.com', 'مدير النظام'],
  ['فاطمة إبراهيم', 'hr@alofuq.com', 'الموارد البشرية'],
  ['خالد أحمد', 'manager@alofuq.com', 'مدير حجز الطيران'],
  ['أمل حسن', 'employee@alofuq.com', 'أخصائية حجز طيران أول'],
  ['سارة حسن', 'sara@alofuq.com', 'محللة برامج سياحية'],
  ['محمد عبدالله', 'mohammed@alofuq.com', 'مسؤول إصدار تذاكر'],
  ['نورا خالد', 'noura@alofuq.com', 'مصممة إعلانات سياحية'],
  ['عمر حسين', 'omar@alofuq.com', 'ممثل خدمة عملاء'],
  ['منيف بواهو', 'muneef@alofuq.com', 'أخصائي علاقات سياحية'],
  ['حسن الجس', 'hassan@alofuq.com', 'مسؤول دعم حجوزات'],
  ['مدير الأراتي', 'arati@alofuq.com', 'مدير مشاريع سياحية'],
  ['منى عبدالرحمن', 'finance-manager@alofuq.com', 'مديرة الإدارة المالية والإيرادات'],
  ['ياسر محمود', 'operations-manager@alofuq.com', 'مدير حجوزات الفنادق والرحلات'],
  ['ريم مصطفى', 'support-manager@alofuq.com', 'مديرة خدمة العملاء'],
  ['طارق حسن', 'marketing-manager@alofuq.com', 'مدير التسويق الإلكتروني'],
  ['ليلى عمر', 'management-manager@alofuq.com', 'مديرة القيادة والإدارة'],
  ...[
    ['عبدالله يوسف', 'محاسب إيرادات'], ['مها سعيد', 'محللة مالية سياحية'], ['مصطفى علي', 'مسؤول فواتير'], ['هدى إبراهيم', 'أخصائية حسابات'],
    ['سامي أحمد', 'منسق حجوزات طيران'], ['داليا محمود', 'محللة برامج سياحية'], ['وليد عمر', 'مشرف فنادق'], ['سلمى حسن', 'أخصائية جودة رحلات'],
    ['إياد خالد', 'ممثل خدمة عملاء'], ['رنا يوسف', 'أخصائية تجربة عميل'], ['مازن علي', 'مشرف دعم حجوزات'], ['نور محمد', 'محللة شكاوى عملاء'],
    ['باسم طارق', 'أخصائي تسويق رقمي'], ['عبير سمير', 'مصممة إعلانات سياحية'], ['فادي جلال', 'مسؤول تواصل أجنبي'], ['جنى مصطفى', 'منسقة حجز وتأكيد'],
    ['زياد أنور', 'مشرف فريق العمل'], ['نهى عادل', 'محللة أداء سياحي'], ['رامي فؤاد', 'منسق برامج سفر'], ['بسمة كمال', 'أخصائية متابعة حجوزات'],
  ].map(([name, position], index) => [name, `staff${String(index + 1).padStart(2, '0')}@alofuq.com`, position]),
];

export async function initLoginPage() {
  if (Auth.isLoggedIn()) {
    Auth.redirectToDashboard();
    return;
  }
  const form = $('#login-form');
  const error = $('#login-error');
  $('#demo-account-summary').textContent = `حسابات العرض التجريبية (${DEMO_ACCOUNTS.length} حساباً)`;
  $('#demo-accounts').innerHTML = DEMO_ACCOUNTS.map(([name, email, label]) => `
    <button type="button" class="demo-chip" data-email="${email}">
      <strong>${name}</strong><span>${label}</span><small>${email}</small>
    </button>`).join('');
  form.addEventListener('submit', async (e) => {
    e.preventDefault();
    error.style.display = 'none';
    const email = $('#email').value.trim();
    const password = $('#password').value;
    const btn = form.querySelector('button');
    btn.disabled = true;
    try {
      const data = await API.login(email, password);
      Auth.setSession(data.user);
      Auth.redirectToDashboard();
    } catch (err) {
      error.textContent = err.message;
      error.style.display = 'block';
    } finally {
      btn.disabled = false;
    }
  });
  $$('.demo-chip').forEach((chip) => {
    chip.addEventListener('click', () => {
      $('#email').value = chip.dataset.email;
      $('#password').value = '123456';
    });
  });

  $('#password-reset-form')?.addEventListener('submit', async (event) => {
    event.preventDefault();
    const resetForm = event.currentTarget;
    const message = $('#password-reset-message');
    const button = resetForm.querySelector('button[type="submit"]');
    message.textContent = '';
    button.disabled = true;
    try {
      const result = await API.requestPasswordReset($('#reset-email').value.trim());
      message.textContent = result.message;
      resetForm.reset();
    } catch (err) {
      message.textContent = err.message;
    } finally {
      button.disabled = false;
    }
  });
}
