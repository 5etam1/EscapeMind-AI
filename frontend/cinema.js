// The browser owns presentation only. Streamlit validates every game action.
export default function cinema({data:d, parentElement, setTriggerValue}) {
  const root = parentElement.querySelector('#escape')
  const $ = selector => root.querySelector(selector)
  const ui = root.local ??= {sound:false, look:50}
  const ticket = [d.room, d.solved, d.page].join('/')
  if (ui.ticket !== ticket) {
    ui.ticket = ticket
    ui.look = 50
    ui.open = d.room === 2 || d.attempts > 0 || d.solved % 3 !== 0
    ui.slot = d.slot
  }
  let pending = false
  const send = (op,value) => {
    if (pending) return
    pending = true
    setTriggerValue('action',{op,value,rev:d.rev})
  }
  const btn = (op,body,cls='',value='',attrs='') =>
    `<button type="button" data-op="${op}" data-value="${esc(value)}" class="${cls}" ${attrs}>${body}</button>`
  const mini = (op,symbol,label) => btn(op, icon(symbol),'mini','',`title="${label}" aria-label="${label}"`)
  const title = (s,h) => `<div class="eyebrow">${s}</div><h2>${h}</h2>`
  const help = btn('help',icon('help')+' How to Play','quiet')
  const back = btn('menu',icon('back')+' Back to Menu','quiet')
  const sound = () => mini('sound',ui.sound?'audio':'mute',ui.sound?'Mute effects':'Enable sound effects')
  const keys = () => `<span class="keys" aria-label="${d.keys} of 3 keys">${[1,2,3].map(i =>
    `<i class="${i<=d.keys?'lit':''}">${icon(i<=d.keys?'key':'lock')}</i>`).join('')}</span>`
  const ambience = '<div class="dust" aria-hidden="true">'+Array.from({length:19},(_,i)=>
    `<i style="left:${(i*37)%99}%;top:${(i*61)%98}%;animation-delay:-${i*1.63}s"></i>`).join('')+'</div>'

  // Short, optional, synthesized switch and key effects. No audio downloads.
  function effect(kind) {
    if (!ui.sound || !window.AudioContext) return
    const ctx = ui.audio ??= new AudioContext()
    ctx.resume()
    const osc = ctx.createOscillator(), gain = ctx.createGain(), t = ctx.currentTime
    const ring = kind === 'key'
    osc.frequency.setValueAtTime(ring?1180:560,t)
    osc.frequency.exponentialRampToValueAtTime(ring?880:115,t+(ring ? .28 : .065))
    gain.gain.setValueAtTime(.038,t)
    gain.gain.exponentialRampToValueAtTime(.0001,t+(ring ? .75 : .09))
    osc.connect(gain).connect(ctx.destination)
    osc.start(t); osc.stop(t+.8)
  }

  function header() {
    const brand = `<div class="brand">${icon('mark')} <span>ESCAPEMIND <em>AI</em></span></div>`
    if (!d.room) return `<header>${brand}<nav>${help}${sound()}</nav></header>`
    const progress = [0,1,2].map(i=>`<i class="${i<d.keys?'done':i+1===d.room?'now':''}"></i>`).join('')
    return `<header>
      <div class="location">${icon('mark')}<div><small>ROOM 0${d.room} / 03 &nbsp; · &nbsp; ${d.mode}</small>
      <strong>${d.name}</strong><div class="progress">${progress}</div></div></div>
      <nav><div class="score"><small>SCORE</small>${d.score}<span> / 90</span></div>
      ${btn('inventory',keys(),'keybox','','aria-label="Inventory" title="Inventory"')}
      ${sound()}${mini('nav','menu','Game menu')}</nav></header>`
  }

  function welcome() {
    const [topic,mode] = ui.slot
    const save = d.saves.find(s=>s.slot[0]===topic && s.slot[1]===mode)
    const others = d.saves.filter(s=>s!==save)
    return `<section class="entry">
      <div class="eyebrow"><i class="beacon"></i> LABORATORY 01 &nbsp; / &nbsp; LOCKDOWN</div>
      <h1>EscapeMind <em>AI</em></h1>
      <div class="tagline">Turn Knowledge Into Adventure</div>
      <div class="setup">
        <label for="topic">MISSION TOPIC</label>
        <div class="select">${icon('layers')}<select id="topic">
        ${d.topics.map((t,i)=>`<option value="${i}" ${t===topic?'selected':''}>${esc(t)}</option>`).join('')}
        </select>${icon('down')}</div>
        <div class="modes">${['Demo','Live'].map(m=>btn('mode',icon(m==='Demo'?'grid':'pulse')+m+' Mode',
          mode===m?'active':'',m,`aria-pressed="${mode===m}" ${m==='Demo'&&!d.demo.includes(topic)?'disabled':''}`)).join('')}</div>
        <p class="note" dir="rtl">${save?`محفوظ في الجلسة دي · ${save.solved} من ٩ ألغاز · ${save.keys} مفاتيح`:
          mode==='Demo'?'نسخة جاهزة من مهمة <bdi>RAG</bdi> من غير استخدام رصيد.':'توليد ألغاز جديدة باستخدام <bdi>Gemini</bdi> من رصيدك. الـ <bdi>Demo</bdi> متاح لـ <bdi>RAG</bdi> بس.'}</p>
        ${btn(save?'resume':'brief',(save?'Resume Game':'Enter the Lab')+icon('arrow'),'gold wide')}
        <div class="row">${save?btn('confirm','Restart Game','quiet'):''}
        ${others.length?btn('saves','Saved missions ('+others.length+')','quiet'):''}</div>
      </div>
    </section><aside class="serial">E M &nbsp; / &nbsp; 0 1 <span></span> ACCESS GATE</aside>`
  }

  function briefing() {
    return `<section class="entry briefing">${title('INCOMING TRANSMISSION','Mission briefing')}
      <div class="doors">${['The Archive','Signal Vault','Core Repair'].map((room,i)=>
        `<div>${icon('lock')} <small>0${i+1}</small>${room}</div>`).join('')}</div>
      <div dir="rtl" class="prose">الإنذار اشتغل. نظام الـ <bdi>AI</bdi> في المعمل اتعطّل وأبواب التلات غرف اتقفلت.
      <p>حلّ ٣ ألغاز في كل غرفة عشان تكسب مفتاحها. محتاج التلات مفاتيح عشان تفتح باب الخروج.</p>
      كل لغز بـ ١٠ نقط. كل غلطة بتخصم ٣ لحد الصفر، وبتفتح تلميحين بالتدريج، وبعدهم الدرس والشرح.</div>
      <div class="row">${btn('begin','Begin Mission'+icon('arrow'),'gold')} ${back}</div>
      <small>${esc(d.slot.join('   /   '))} MODE</small>
    </section>`
  }

  function assist() {
    if (!d.attempts) return ''
    const lost = Math.min(3,Math.max(0,10-3*(d.attempts-1)))
    return `<div class="assist" role="status">
      <strong dir="rtl">جرّب تاني <bdi>${lost?'−'+lost+' pts':'0 pts'}</bdi></strong>
      ${d.hints.map((h,i)=>btn('hint',icon('light')+' Hint '+(i+1),'tool',i)).join('')}
      ${d.resource?link(d.resource):''}${d.explanation?btn('explain','Explanation','tool'):''}
      ${btn('previous','Last attempt','quiet')}</div>`
  }

  function terminal() {
    const archive = d.room===1
    const label = ['','Archive access','Sequence console','Core diagnostics'][d.room]
    return `<section class="terminal room${d.room}">
      <div class="rail">${icon(archive?'diamond':'pulse')} ${label} <span>0${d.solved%3+1} / 03</span>
        <i></i><b>${d.points} / 10 pts</b> ${mini('intro','help','Room briefing')}
        ${mini('hide','close','Inspect room')}</div>
      ${assist()}
      ${d.scenario?`<div class="scenario"><small>FAULT &nbsp; 0${d.solved%3+1}</small>${text(d.scenario)}</div>`:''}
      <h3>${text(d.question)}</h3>
      ${d.room===2?ordering():`<div class="options">${d.options.map((o,i)=>
        btn('choice',`<span>${'ABCD'[i]}</span>${text(o)}`,'option',i)).join('')}</div>`}
    </section>`
  }

  function explore() {
    const ready = d.pieces.length===4
    return `<section class="world" aria-label="Search the laboratory">
      ${d.objects.map(([name,x,y,w,h],i)=>btn('inspect',`<span>${name}</span>`,
        'object '+(d.hits.includes(i)?'hit':d.seen.includes(i)?'empty':''),i,
        `aria-label="Inspect ${name}" style="left:${x}%;top:${y}%;width:${w}%;height:${h}%"`)).join('')}
      </section>
      <div class="pan">${mini('left','back','Look left')}${mini('right','arrow','Look right')}</div>
      <section class="explore">
        <div class="readout" role="status">${d.last==null?'':`<small>${esc(d.objects[d.last][0])}</small>`}
          ${d.last==null?'فتّش الأجهزة والمكتب. دوّر على ٤ قطع مخفية.':
          d.hits.includes(d.last)?'تم تأمين القطعة في المخزون.':'فتّشت هنا. مفيش قطعة في المكان ده.'}</div>
        <div class="row">${btn('scan',icon('scan')+' Scan','tool')}
        ${btn('inventory',icon('layers')+' Fragments &nbsp; '+d.pieces.length+' / 4','tool')}
        ${ready?btn('open','Sequence'+icon('arrow'),'gold'):mini('intro','help','Room briefing')}</div>
      </section>`
  }

  function ordering() {
    const ordered = d.order.map(i=>d.pieces.find(p=>p.id===i))
    const remaining = d.pieces.filter(p=>!d.order.includes(p.id))
    return `<div class="ordering"><small>DRAG & DROP · 01 → 04</small>
      <span dir="rtl">اسحب خطوة فوق التانية عشان تبدّل مكانهم، أو اضغط على الخطوات بالترتيب.</span></div>
      <div class="sequence">${ordered.concat(remaining).map((p,i)=>{
        const used = i<ordered.length
        return btn('piece',`<span>⠿ 0${i+1}</span>${text(p.text)}`,'option '+(used?'added':''),p.id)
      }).join('')}</div>
      <div class="row">${btn('clear','Clear order','quiet','',ordered.length?'':'disabled')}
      ${btn('check','Check pipeline'+icon('arrow'),'gold')}</div>`
  }

  function puzzle() {
    if (d.room===2 && d.pieces.length<4) return explore()
    if (ui.open) return terminal()
    if (d.room===2) return explore()
    const archive=d.room===1
    return `<section class="discovery ${archive?'vault':'core'}">
      ${btn('open',icon(archive?'lock':'chip')+(archive?'Access vault':'Run diagnostics'),'target')}
      <div class="cue">${btn('intro',icon('help')+' Room briefing','quiet')}
      <span dir="rtl">${archive?'افحص قفل الخزنة عشان تبدأ.':'شغّل لوحة التحكّم عشان تحدد العطل.'}</span></div></section>`
  }

  function feedback() {
    const key = d.scene==='key'
    return `<section class="result ${key?'award':''}">
      ${key?`<div class="medal">${icon('key')}</div>`:''}
      ${title(key?d.name+'  /  CLEARED':'ANSWER VERIFIED',key?'Key 0'+d.keys+' collected':'Access granted')}
      <strong class="credit">${icon('check')} إجابة صح &nbsp; <bdi>+${d.points} / 10 pts</bdi></strong>
      <p class="answer" dir="rtl">${text(d.correct)}</p>
      <div class="row">${btn('continue',(d.keys===3?'Escape':'Continue')+icon('arrow'),'gold')}
      ${btn('explain','Explanation','tool')}${link(d.resource)}</div></section>`
  }

  const finishActions = () => `<div class="row">${btn('again',icon('redo')+' Play Again','quiet')}${back}</div>`
  function victory() {
    const focus = d.memory.weak_concepts[0] || d.memory.practice_concepts[0]
    return `<section class="result end">${title(d.rooms.length+' / 3 ROOMS COMPLETE','System restored')}
      ${keys()}<div class="total">${d.score} <em>/ 90 · ${d.percentage}%</em></div>
      <p dir="rtl">جمعت المفاتيح وفتحت آخر باب! ${focus ?
        'ابدأ مراجعتك بـ '+text(focus)+'.' : 'حلّيت كل الألغاز من أول محاولة. جرّب تشرح الفكرة لزميلك!'}</p>
      ${btn('report','Learning report'+icon('arrow'),'gold')}
      ${finishActions()}</section>`
  }

  function report() {
    const groups = [
      ['Strong','strong_concepts','حلّيت الألغاز دي من أول محاولة.','مفيش مفاهيم مسجلة في الفئة دي.'],
      ['Practice','practice_concepts','متوسط المحاولات أكبر من واحدة وأقل من ٣.','مفيش مفاهيم مسجلة في الفئة دي.'],
      ['Weak','weak_concepts','متوسط المحاولات ٣ أو أكتر.','مفيش نقاط ضعف ظهرت في الجولة دي.']
    ]
    return `<article class="recap">${title('MISSION COMPLETE · '+text(d.topic),'Learning report')}
      <strong>${d.score} / 90 · ${d.percentage}%</strong>
      <div class="numbers">${[['Keys',d.keys+'/3'],['Rooms',d.rooms.length+'/3'],['Puzzles',d.solved+'/9'],
        ['Mistakes',d.mistakes],['Hints',d.hints]].map(([name,value])=>
        `<div><small>${name}</small>${value}</div>`).join('')}</div>
      ${d.rooms.map(r=>`<div class="room-score">${text(r.name)}<small>${r.puzzles} puzzles</small><b>${r.score}/30</b></div>`).join('')}
      ${groups.map(([name,key,tip,empty])=>{
        const concepts=d.memory[key]
        return `<h4>${name} Concepts</h4><div dir="rtl">${concepts.length?tip:empty}</div>
          ${concepts.map(c=>`<div class="concept">${text(c)}
            ${(d.links[c]||[]).map(link).join('')}</div>`).join('')}`
      }).join('')}
      ${d.lecture?'<h4>RAG with LangChain · مراجعة عامة</h4>'+link(d.lecture):''}
      <section class="tutor">
        <h4>Report tutor · اسأل عن نتيجتك</h4>
        ${d.missed.map((item,i)=>`<details><summary>Item ${i+1} · ${text(item.concept)}</summary>
          <p dir="auto">${text(item.question)}</p>
          <p>✓ ${text(item.answer)}</p><p dir="auto">${text(item.explanation)}</p>
          ${btn('ask','Explain item '+(i+1),'tool','Explain item '+(i+1))}</details>`).join('')}
        <div role="log">${d.turns.map(t=>`<div class="turn ${t.role==='user'?'mine':''}">
          <small>${t.role==='user'?'You':'Tutor'}</small>
          ${t.engine?`<span class="source-badge" dir="auto">${esc([t.engine,t.source,t.error].filter(Boolean).join(' · '))}</span>`:''}
          <div class="response" dir="auto">${esc(t.content)}</div></div>`).join('')}</div>
        ${btn('ask','Explain my score','tool','What was my score?')}
        ${btn('ask','غلطت في إيه؟','tool','غلطت في إيه؟')}
        <form><input dir="auto" maxlength="600" aria-label="Ask the report tutor" placeholder="Ask a follow-up · اسأل هنا">
          <button class="gold" type="submit">Send</button></form>
        <small role="status">Questions may use Gemini · قد تُرسل أسئلتك إلى Gemini</small>
      </section>
      ${finishActions()}</article>`
  }

  function loading() {
    if (d.error) return `<section class="result">${title('CONNECTION INTERRUPTED','Room paused')}
      <p dir="rtl">${text(d.error)}</p><div class="row">${btn('retry','Retry','gold')}
      ${d.live?btn('demo','Pause Live · RAG Demo','tool'):''} ${back}</div></section>`
    return `<section class="result"><div class="spinner"></div>${title('REQUEST IN PROGRESS','Preparing '+d.name)}
      <p role="status" dir="rtl">بنجهّز الغرفة على حسب تقدّمك…</p>
      <p><span id="time">${d.elapsed}</span>s / ${d.limit}s</p>
      <div class="row">${btn('cancel','Cancel','tool')}${back}</div></section>`
  }

  function popup(op,value) {
    let body=''
    switch(op) {
      case 'help':
        body=title('FIELD GUIDE','How to Play')+`<div dir="rtl" class="prose">
        حلّ ٣ ألغاز في كل غرفة واجمع ٣ مفاتيح عشان تخرج. كل لغز بيبدأ بـ ١٠ نقط.
        <p>الغلطة بتخصم ٣ نقط لحد الصفر. أول غلطتين بيفتحوا تلميحين، التالتة رابط الدرس والرابعة الشرح.</p>
        <p>افحص المكان باللمس أو الماوس أو <bdi>Tab + Enter</bdi>. اضغط على المفاتيح فوق عشان تشوف المخزون.</p>
        <p>من القائمة اختار <bdi>Back to Menu</bdi> وارجع بـ <bdi>Resume Game</bdi> في نفس الجلسة. الرجوع أثناء التحميل بيوقف الطلب.</p></div>`
        break
      case 'nav':
        body=title('MISSION CONTROL',esc(d.topic))+`<div class="menu">${back}${help}
        ${btn('inventory',icon('key')+' Inventory','quiet')}
        ${btn('confirm',icon('redo')+' Restart Game','quiet')}</div>`
        break
      case 'confirm':
        body=title('RESET PROGRESS','Restart Game?')+
          '<p dir="rtl">هتفقد تقدّمك ومفاتيحك في المهمة دي وهتبدأ من الأول. متأكد؟</p>'+
          '<div class="row">'+btn('close','Keep Progress','tool')+btn('restart','Confirm Restart','gold')+'</div>'
        break
      case 'saves':
        body=title('CURRENT SESSION','Saved missions')+d.saves.map((s,i)=>btn('saved',esc(s.slot.join(' · '))+' — '+s.solved+'/9','tool',i)).join('')
        break
      case 'inventory':
        body=title('FIELD KIT','Inventory')+keys()+' '+d.keys+' / 3 keys'+
          (d.pieces?'<h4>Fragments · '+d.pieces.length+'/4</h4>'+d.pieces.map(p=>'<p>'+text(p.text)+'</p>').join(''):'')
        break
      case 'report': body=report();break
      case 'previous': body=title('ATTEMPT '+d.attempts,'Last attempt')+text(d.previous);break
      case 'hint': body=title('ASSISTANCE','Hint '+(Number(value)+1))+text(d.hints[value]);break
      case 'intro': body=title('ROOM 0'+d.room,d.name)+text(d.intro);break
      case 'explain': body=title('REVIEW','Explanation')+text(d.explanation);break
      default:return false
    }
    const dialog=$('dialog')
    dialog.innerHTML=mini('close','close','Close')+body
    if (!dialog.open) dialog.showModal()
    dialog.scrollTop=0
    return true
  }

  function paint() {
    const page={welcome,briefing,puzzle,feedback,victory,loading,error:loading}[d.page]
    root.className=d.page+' scene-'+d.scene
    root.dataset.rev=d.rev
    root.innerHTML=ambience+header()+page()+'<dialog aria-label="Mission controls"></dialog>'
    if ($('#topic')) $('#topic').onchange=e=>{
      const topic=d.topics[Number(e.target.value)]
      ui.slot=[topic,d.demo.includes(topic)?'Demo':'Live']
      paint()
      $('#topic').focus()
    }
    document.documentElement.style.setProperty('--look',ui.look+'%')
    root.scrollTop=0
  }

  function look(value) {
    ui.look=Math.min(100,Math.max(0,value))
    document.documentElement.style.setProperty('--look',ui.look+'%')
  }
  root.onfocusin=e=>{
    if (e.target.matches('.object:focus-visible') && innerWidth/innerHeight<1.77)
      look(d.objects[e.target.dataset.value][1])
  }
  // Pan with a horizontal swipe on narrow touch screens.
  root.ontouchstart=e=>{ui.touch=e.target.closest('.world')?e.touches[0].clientX:null}
  root.ontouchend=e=>{
    if (ui.touch==null) return
    const dx=ui.touch-e.changedTouches[0].clientX
    if (Math.abs(dx)>35 && innerWidth/innerHeight<1.77)
      look(ui.look+100*dx/(1.7768*innerHeight-innerWidth))
    ui.touch=null
  }
  // Drag swaps positions. A tap still builds a sequence one step at a time.
  let drag, suppressClick=false
  root.onpointerdown=e=>{
    const card=e.target.closest('[data-op="piece"]')
    if (!e.isPrimary || e.button!==0) return
    suppressClick=false
    if (!card || pending) return
    card.setPointerCapture(e.pointerId)
    drag={card,x:e.clientX,y:e.clientY,id:e.pointerId}
  }
  root.onpointermove=e=>{
    if (!drag || drag.id!==e.pointerId) return
    const dx=e.clientX-drag.x, dy=e.clientY-drag.y
    if (!drag.active && Math.hypot(dx,dy)<6) return
    drag.active=true
    drag.card.classList.add('moving')
    drag.card.style.translate=dx+'px '+dy+'px'
    drag.target?.classList.remove('drop')
    drag.target=[...root.querySelectorAll('.sequence button')].find(card=>{
      if (card===drag.card) return false
      const r=card.getBoundingClientRect()
      return e.clientX>=r.left && e.clientX<=r.right && e.clientY>=r.top && e.clientY<=r.bottom
    })
    drag.target?.classList.add('drop')
  }
  root.onpointerup=root.onpointercancel=root.onlostpointercapture=e=>{
    if (!drag || drag.id!==e.pointerId) return
    const {card,target,active}=drag
    drag=null
    suppressClick=!!active
    card.style.translate=''
    card.classList.remove('moving')
    target?.classList.remove('drop')
    if (!target || e.type!=='pointerup') return
    const cards=[...root.querySelectorAll('.sequence button')]
    const order=cards.map(c=>Number(c.dataset.value))
    const i=cards.indexOf(card), j=cards.indexOf(target)
    ;[order[i],order[j]]=[order[j],order[i]]
    send('order',order)
  }
  function ask(value) {
    if (pending || !value.trim()) return
    $('.tutor [role="status"]').textContent='Checking report…'
    $('.tutor input').disabled=true
    send('tutor',value.trim())
  }
  root.onsubmit=e=>{
    e.preventDefault()
    if(e.target.matches('.tutor form')) ask($('.tutor input').value)
  }
  root.onclick=e=>{
    if (suppressClick && e.detail) return
    const b=e.target.closest('button')
    if(!b || pending) return
    const {op,value}=b.dataset
    if(!op) return
    if(op==='ask') return ask(value)
    if (e.detail===0 && ['inspect','piece','choice'].includes(op))
      ui.focus=`[data-op="${op}"][data-value="${value}"]`
    if(op==='sound') {
      ui.sound=!ui.sound
      b.outerHTML=sound()
      effect()
      return
    }
    effect()
    if(popup(op,value))return
    switch(op) {
      case 'close': $('dialog').close();break
      case 'mode':ui.slot=[ui.slot[0],value];paint();break
      case 'resume':case 'restart':case 'brief':send(op,ui.slot);break
      case 'saved':send('resume',d.saves[Number(value)].slot);break
      case 'open':case 'hide':ui.open=op==='open';paint();break
      case 'left':case 'right':look(ui.look+(op==='left'?-1:1)*Math.min(40,40*innerWidth/innerHeight));break
      case 'scan':
        for(const el of root.querySelectorAll('.object:not(.empty,.hit)')) {
          el.animate([{background:'#73ffdf30',outline:'1px solid #b6ffe7'},{background:'transparent',outline:'1px solid transparent'}],2200)
        }
        break
      case 'inspect':ui.open=true;send('inspect',Number(value));break
      case 'choice':send('answer',Number(value));break
      case 'clear':send('order',[]);break
      case 'piece':{
        const id=Number(value)
        send('order',d.order.includes(id)?d.order.filter(k=>k!==id):[...d.order,id])
        break
      }
      case 'check':send('answer',[...root.querySelectorAll('.sequence button')].map(c=>Number(c.dataset.value)));break
      case 'begin':case 'continue':
        if((d.scene==='key'||op==='begin')&&!matchMedia('(prefers-reduced-motion: reduce)').matches){
          root.insertAdjacentHTML('beforeend','<div class="gate"><i></i><i></i></div>')
          setTimeout(()=>send(op),690)
        }else send(op)
        break
      default:send(op)
    }
  }
  paint()
  if(d.page==='victory' && d.turns.length) {
    popup('report')
    $('.tutor input').focus({preventScroll:true})
    $('.tutor form').scrollIntoView({block:'nearest'})
  }
  // Familiar key positions make successive operations reachable from the keyboard.
  if (ui.focus && d.page==='puzzle') {
    const next = $(ui.focus) || $('.option') || $('.target')
    if (next) next.focus({preventScroll:false})
  }
  ui.focus=null
  if(d.scene==='key') effect('key')
  if(d.page==='loading'){
    let elapsed=d.elapsed
    const timer=setInterval(()=>{if($('#time')) $('#time').textContent=++elapsed},1000)
    return ()=>clearInterval(timer)
  }
}
