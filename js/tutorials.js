/**
 * YouTube Wiring Tutorials Manager for Electrical Wiring Simulator
 * Provides verified educational French video tutorials for each electrical montage.
 * Supports Desktop & Mobile interfaces with isolated click handling (no accidental exercise selection).
 */

const MONTAGE_TUTORIALS = {
  'SA': {
    id: 'SA',
    titleFr: 'Simple allumage',
    titleAr: 'الإنارة البسيطة',
    videoUrl: 'https://www.youtube.com/watch?v=puPfaiZGFrM',
    channel: 'Electrotoile',
    descriptionFr: 'Câblage d\'un interrupteur simple allumage (NFC 15-100)',
    descriptionAr: 'طريقة توصيل قاطعة الإنارة البسيطة وفق المعايير'
  },
  'DA': {
    id: 'DA',
    titleFr: 'Double allumage',
    titleAr: 'الإنارة المزدوجة',
    videoUrl: 'https://www.youtube.com/watch?v=aSt7Q_gg5ro',
    channel: 'Electrotoile',
    descriptionFr: 'Câblage d\'un interrupteur double allumage',
    descriptionAr: 'توصيل قاطعتين مستقلتين للإنارة المزدوجة'
  },
  'VV': {
    id: 'VV',
    titleFr: 'Va-et-vient',
    titleAr: 'الإنارة ذهاب وإياب',
    videoUrl: 'https://www.youtube.com/watch?v=JDVHSK7ieO8',
    channel: 'Electrotoile',
    descriptionFr: 'Câblage et schéma des interrupteurs va-et-vient',
    descriptionAr: 'مخطط وتوصيل دارة الإنارة ذهاب وإياب'
  },
  'TL': {
    id: 'TL',
    titleFr: 'Télérupteur',
    titleAr: 'المرحل النبضي',
    videoUrl: 'https://www.youtube.com/watch?v=eyU7K4USjXY',
    channel: 'Electrotoile',
    descriptionFr: 'Câblage d\'un télérupteur unipolaire 4 fils',
    descriptionAr: 'توصيل المرحل النبضي 4 أسلاك مع أزرار ضاغطة'
  },
  'MIN': {
    id: 'MIN',
    titleFr: 'Minuterie d\'escalier',
    titleAr: 'مؤقت إنارة السلالم',
    videoUrl: 'https://www.youtube.com/watch?v=Jmiw4vHU2K4',
    channel: 'Electrotoile',
    descriptionFr: 'Schéma et raccordement d\'une minuterie d\'éclairage',
    descriptionAr: 'توصيل مؤقت إنارة السلالم مع أزرار ضاغطة ومصابيح'
  },
  'SONNERIE': {
    id: 'SONNERIE',
    titleFr: 'Montage de sonnerie',
    titleAr: 'دارة الجرس الكهربائي',
    videoUrl: 'https://www.youtube.com/watch?v=2w-cXH0Sbao',
    channel: 'Electrotoile',
    descriptionFr: 'Câblage d\'une sonnerie filaire avec bouton poussoir',
    descriptionAr: 'توصيل جرس الباب السلكي مع زر الدفع الضاغط'
  },
  'GACHE': {
    id: 'GACHE',
    titleFr: 'Commande de gâche électrique',
    titleAr: 'التحكم في القفل الكهربائي للباب',
    videoUrl: 'https://www.youtube.com/watch?v=01k6I4xWws4',
    channel: 'Tutoriel Électrique',
    descriptionFr: 'Câblage d\'une gâche électrique avec bouton poussoir et contact à clé',
    descriptionAr: 'توصيل قفل الباب الكهربائي بزر ضاغط وقاطعة بمفتاح'
  },
  'SIGNALISATION': {
    id: 'SIGNALISATION',
    titleFr: 'Commande à distance et signalisation (Jour/Nuit)',
    titleAr: 'التحكم عن بعد والإشعار (نهار / ليل)',
    videoUrl: 'https://www.youtube.com/watch?v=FZXlvpeQZqw',
    channel: 'Tutoriel Électrique',
    descriptionFr: 'Commande de gâche et sonnerie avec commutateur jour-nuit pour gardien',
    descriptionAr: 'نظام الدخول والإشعار: تحكم نهار/ليل مع قفل كهربائي وجرس الحارس'
  }
};

const EXERCISE_TO_MONTAGE = {
  'build_sa': 'SA',
  'fault_sa_wrong_return': 'SA',
  'build_da': 'DA',
  'fault_da_bridge_missing': 'DA',
  'build_vv': 'VV',
  'fault_vv_inverted_common': 'VV',
  'build_tl': 'TL',
  'fault_tl_button_neutral': 'TL',
  'build_min': 'MIN',
  'fault_min_supply_control': 'MIN',
  'build_sonnerie': 'SONNERIE',
  'fault_sonnerie': 'SONNERIE',
  'build_gache': 'GACHE',
  'fault_gache': 'GACHE',
  'build_signalisation': 'SIGNALISATION',
  'fault_signalisation': 'SIGNALISATION'
};

class MontageTutorialManager {
  constructor() {
    this.tutorials = MONTAGE_TUTORIALS;
    this.exerciseMap = EXERCISE_TO_MONTAGE;
  }

  getTutorial(key) {
    if (!key) return null;
    if (this.tutorials[key]) return this.tutorials[key];
    const montageKey = this.exerciseMap[key];
    if (montageKey && this.tutorials[montageKey]) {
      return this.tutorials[montageKey];
    }
    // Try case-insensitive lookup
    const upper = String(key).toUpperCase();
    if (this.tutorials[upper]) return this.tutorials[upper];
    return null;
  }

  openTutorial(key, event) {
    if (event) {
      if (typeof event.stopPropagation === 'function') event.stopPropagation();
      if (typeof event.preventDefault === 'function') event.preventDefault();
      if (event.cancelBubble !== undefined) event.cancelBubble = true;
    }

    const tut = this.getTutorial(key);
    if (!tut || !tut.videoUrl) {
      this.showToast('عذراً، فيديو الشرح لهذا التركيب قيد الإعداد والإضافة قريباً.');
      return false;
    }

    // Open video directly in new tab with secure opener attributes
    const openedWindow = window.open(tut.videoUrl, '_blank', 'noopener,noreferrer');
    if (!openedWindow) {
      // Fallback if popups blocked
      window.location.href = tut.videoUrl;
    }

    this.showToast(`▶️ جارٍ فتح فيديو الشرح على YouTube: ${tut.titleFr}`);
    return true;
  }

  renderTutorialButton(key, customClass = '') {
    const tut = this.getTutorial(key);
    if (!tut) return '';

    const tooltip = `مشاهدة فيديو الشرح العملي (YouTube) - ${tut.titleFr}`;
    const baseClass = 'montage-tutorial-btn inline-flex items-center justify-center rounded-full text-amber-300 bg-amber-500/20 hover:bg-amber-500 hover:text-slate-950 border border-amber-500/40 shadow-sm transition-all duration-200 cursor-pointer';

    return `
      <button type="button"
              class="${baseClass} ${customClass}"
              title="${tooltip}"
              aria-label="${tooltip}"
              data-tutorial-key="${key}"
              onclick="window.tutorialsManager.openTutorial('${key}', event)">
        <i class="fa-solid fa-circle-question pointer-events-none"></i>
      </button>
    `.trim();
  }

  showToast(message) {
    const existing = document.getElementById('tutorialToast');
    if (existing) existing.remove();

    const toast = document.createElement('div');
    toast.id = 'tutorialToast';
    toast.className = 'fixed bottom-5 left-1/2 -translate-x-1/2 z-50 bg-slate-900/95 text-amber-300 border border-amber-500/50 shadow-2xl px-4 py-2.5 rounded-xl text-xs font-bold flex items-center gap-2.5 backdrop-blur animate-fade-in pointer-events-none';
    toast.innerHTML = `<i class="fa-brands fa-youtube text-red-500 text-base"></i><span>${message}</span>`;
    document.body.appendChild(toast);

    setTimeout(() => {
      if (toast.parentNode) {
        toast.style.opacity = '0';
        toast.style.transition = 'opacity 0.4s ease';
        setTimeout(() => toast.remove(), 400);
      }
    }, 2800);
  }
}

// Global instance
window.MONTAGE_TUTORIALS = MONTAGE_TUTORIALS;
window.tutorialsManager = new MontageTutorialManager();
