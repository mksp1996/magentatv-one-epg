/* MagentaTV One EPG — original, dependency-free Lovelace card. */
(() => {
  const TAG = "magentatv-epg-card";
  if (customElements.get(TAG)) return;
  const DOMAIN = "magentatv_one_epg";
  const HOUR = 3600000;
  const fmt = new Intl.DateTimeFormat("de-DE", { hour:"2-digit", minute:"2-digit" });
  const dateFmt = new Intl.DateTimeFormat("de-DE", { weekday:"short", day:"2-digit", month:"2-digit" });
  function el(tag, cls, text) {
    const node = document.createElement(tag);
    if (cls) node.className = cls;
    if (text !== undefined) node.textContent = text;
    return node;
  }
  function btn(label, action, cls="") {
    const b = el("button", cls, label);
    b.type = "button";
    b.onclick = action;
    return b;
  }
  class MagentaEPGCard extends HTMLElement {
    constructor() {
      super();
      this.attachShadow({mode:"open"});
      this.query = "";
      this.offset = 0;
      this.mappedOnly = false;
      this.followNow = true;
      this.start = this.nowStart();
      this.req = 0;
      this.data = null;
    }
    setConfig(config) {
      this.config = {...config, hours: Math.max(1, Math.min(12, Math.round(Number(config.hours)||3))),
        rows: Math.max(5, Math.min(50, Math.round(Number(config.rows)||20)))};
      this.mappedOnly = config.mapped_only === true;
      this.offset = 0;
      this.build();
      this.refresh();
    }
    static getStubConfig() { return {hours:3, rows:20}; }
    getCardSize() { return 12; }
    getGridOptions() { return {columns:"full", rows:"auto", min_columns:6}; }
    set hass(hass) {
      const first = !this._hass;
      this._hass = hass;
      if (first) this.refresh();
    }
    connectedCallback() {
      if (!this.timer) this.timer = setInterval(() => {
        if (this.followNow) this.start = this.nowStart();
        this.refresh();
      }, 60000);
      if (this.config && this._hass) this.refresh();
    }
    disconnectedCallback() {
      clearInterval(this.timer);
      this.timer = null;
      clearTimeout(this.searchTimer);
    }
    nowStart() { return Math.floor(Date.now() / (HOUR/2)) * (HOUR/2); }
    build() {
      this.shadowRoot.innerHTML = `<style>
        :host{display:block;color:var(--primary-text-color);font-family:var(--paper-font-body1_-_font-family,Roboto,Arial,sans-serif)}
        ha-card{overflow:hidden;padding:0;--accent:var(--primary-color,#03a9f4)}
        .head{padding:18px 18px 12px;display:flex;align-items:flex-start;justify-content:space-between;gap:12px}
        h2{margin:0;font-size:21px;font-weight:600;letter-spacing:-.3px}.sub{color:var(--secondary-text-color);font-size:12px;margin-top:5px}
        .controls{display:flex;flex-wrap:wrap;align-items:center;gap:8px;padding:0 18px 14px}
        button,input{box-sizing:border-box;font:inherit;color:inherit}
        button{cursor:pointer;border:1px solid var(--divider-color,#8884);background:var(--secondary-background-color,transparent);border-radius:8px;padding:8px 11px;font-size:13px;font-weight:500;min-height:36px}
        button:hover{border-color:var(--accent);filter:brightness(1.05)}
        button:focus-visible,input:focus-visible{outline:2px solid var(--accent);outline-offset:2px}
        button:disabled{opacity:.42;cursor:default}
        .primary{background:var(--accent);color:var(--text-primary-color,#fff);border-color:transparent}
        .date{font-size:13px;font-weight:600;min-width:100px;text-align:center}
        .search{flex:1;min-width:150px;max-width:280px;padding:9px 10px;border:1px solid var(--divider-color);border-radius:8px;background:var(--card-background-color);font-size:14px}
        .toggle{font-size:12px;display:flex;align-items:center;gap:5px;cursor:pointer}
        .message{padding:16px 18px;color:var(--secondary-text-color);font-size:14px;line-height:1.55}
        .scroll{overflow:auto;max-height:680px;position:relative;border-block:1px solid var(--divider-color)}
        .grid{min-width:calc(140px + var(--timeline-width));display:grid;grid-template-columns:140px minmax(var(--timeline-width),1fr)}
        .sticky{position:sticky;left:0;z-index:3;background:var(--card-background-color,#202020)}
        .timeheader{position:sticky;top:0;z-index:5;height:40px;border-bottom:1px solid var(--divider-color);background:var(--card-background-color,#202020)}
        .corner{z-index:6;left:0;top:0;display:flex;align-items:center;padding:0 12px;font-size:11px;color:var(--secondary-text-color);font-weight:600}
        .axis{position:relative}.tick{position:absolute;top:0;height:100%;border-left:1px solid var(--divider-color);box-sizing:border-box;padding:11px 6px;font-size:11px;white-space:nowrap;color:var(--secondary-text-color)}
        .station{height:60px;display:flex;align-items:center;box-sizing:border-box;padding:5px 10px;border-bottom:1px solid var(--divider-color);gap:7px;min-width:0}
        .station .label{min-width:0;text-align:left;overflow:hidden;text-overflow:ellipsis;white-space:nowrap;font-size:13px;font-weight:600;line-height:1.4}
        .station .number{font-size:10px;color:var(--secondary-text-color);min-width:15px}
        .station button{border:0;background:none;text-align:left;padding:3px;white-space:nowrap;overflow:hidden;text-overflow:ellipsis;width:100%}
        .lane{height:60px;position:relative;border-bottom:1px solid var(--divider-color);box-sizing:border-box;background-image:linear-gradient(to right,var(--divider-color) 1px,transparent 1px);background-size:var(--tick-width) 100%}
        .program{position:absolute;top:5px;height:49px;box-sizing:border-box;min-width:0;overflow:hidden;border:1px solid var(--divider-color);border-left:3px solid var(--secondary-text-color);background:var(--secondary-background-color,#8881);border-radius:6px;padding:5px 7px;text-align:left;line-height:1.15;}
        .program.running{border-left-color:var(--accent);background:color-mix(in srgb,var(--accent) 12%,var(--card-background-color));}
        .program .title{display:block;overflow:hidden;text-overflow:ellipsis;white-space:nowrap;font-weight:600;font-size:12px}
        .program .time{display:block;overflow:hidden;white-space:nowrap;color:var(--secondary-text-color);font-size:10px;margin-top:4px}
        .nowline{position:absolute;top:0;bottom:0;width:2px;background:var(--accent);pointer-events:none;z-index:2}
        .footer{display:flex;align-items:center;gap:8px;justify-content:space-between;padding:12px 18px;flex-wrap:wrap;font-size:12px;color:var(--secondary-text-color)}
        .detail{padding:16px 18px;border-top:1px solid var(--divider-color);line-height:1.5}.detail h3{margin:0 0 4px;font-size:17px}
        .detail p{margin:8px 0;font-size:13px}.detail .close{float:right}.detail .meta{font-size:12px;color:var(--secondary-text-color)}
        .notice{font-size:12px;color:var(--secondary-text-color);padding:0 18px 12px}
        @media(max-width:500px){.head,.controls,.footer,.detail{padding-left:12px;padding-right:12px}.grid{grid-template-columns:115px minmax(var(--timeline-width),1fr);min-width:calc(115px + var(--timeline-width))}.date{min-width:80px}}
      </style>`;
      const card = el("ha-card");
      const head = el("div","head");
      const heading = el("div"); heading.append(el("h2","",this.config.title||"MagentaTV Programmübersicht"));
      this.sub = el("div","sub","TV-Programm • XMLTV"); heading.append(this.sub);
      head.append(heading,btn("Aktualisieren",()=>this.refresh()));
      const controls = el("div","controls");
      this.prev = btn("‹",()=>this.move(-1)); this.prev.ariaLabel="Vorheriger Zeitraum";
      this.next = btn("›",()=>this.move(1)); this.next.ariaLabel="Nächster Zeitraum";
      this.date = el("span","date");
      const now = btn("Jetzt",()=>{this.followNow=true;this.start=this.nowStart(); this.refresh();},"primary");
      const search = el("input","search"); search.type="search";search.placeholder="Sender suchen";search.ariaLabel="Sender suchen"; search.value=this.query;
      search.oninput=()=>{clearTimeout(this.searchTimer);this.query=search.value.slice(0,100);this.offset=0;this.searchTimer=setTimeout(()=>this.refresh(),250);};
      const toggle=el("label","toggle"); const check=el("input");check.type="checkbox";check.checked=this.mappedOnly;
      check.onchange=()=>{this.mappedOnly=check.checked;this.offset=0;this.refresh();};toggle.append(check,document.createTextNode("Meine Sender"));
      controls.append(now,this.prev,this.date,this.next,search,toggle);
      this.area=el("div");this.area.append(el("div","message","Programmdaten werden geladen …"));
      this.detailArea=el("div");this.footer=el("div","footer");this.notice=el("div","notice");
      card.append(head,controls,this.area,this.detailArea,this.footer,this.notice);this.shadowRoot.append(card);
      this.updateDate();
    }
    updateDate() {
      if (this.date) this.date.textContent=dateFmt.format(this.start)+" · "+fmt.format(this.start);
      if (this.prev) this.prev.disabled=this.start-this.config.hours*HOUR<Date.now()-5.5*HOUR;
      if (this.next) this.next.disabled=this.start+this.config.hours*HOUR>Date.now()+6*24*HOUR;
    }
    move(direction) {
      this.followNow=false;this.start+=direction*this.config.hours*HOUR;
      this.refresh();
    }
    async refresh() {
      if (!this._hass || !this.config || !this.area) return;
      this.updateDate();
      const seq = ++this.req;
      const data={start:new Date(this.start).toISOString(),hours:this.config.hours, query:this.query,
        offset:this.offset, limit:this.config.rows,mapped_only:this.mappedOnly};
      if(this.config.entry_id) data.entry_id=this.config.entry_id;
      try {
        const res=await this._hass.callWS({type:"call_service",domain:DOMAIN,service:"get_guide",
          service_data:data,return_response:true});
        if(seq!==this.req)return;
        if(!res?.response?.rows)throw Error("Keine Programmdaten empfangen.");
        this.data=res.response;
        this.render(this.data);
      } catch(e) {
        if(seq!==this.req)return;
        this.data=null;
        this.area.replaceChildren(el("div","message","EPG nicht verfügbar. "+(e.message||"Bitte die Integration und die XMLTV-Quelle prüfen.")));
        this.footer.replaceChildren();
        this.notice.textContent="Beim ersten Start kann der Abruf kurz dauern. Danach auf Aktualisieren tippen.";
      }
    }
    render(d) {
      this.sub.textContent=d.source+" · "+d.total+" Sender";
      this.notice.textContent=d.mapped_count ? "Senderwechsel nur bei zugeordneten Sendern. Quelle zeigt Programmplanung, nicht den aktuellen Boxzustand." :
        "Die Programmübersicht funktioniert ohne Senderliste. Zum Umschalten Sendernummern und XMLTV-IDs in der Integration zuordnen.";
      if(!d.rows.length){this.area.replaceChildren(el("div","message",this.mappedOnly?"Keine zugeordneten Sender. Haken bei „Meine Sender“ entfernen oder Senderliste konfigurieren.":"Keine Sender gefunden."));}
      else {
        const oldScroll=this.area.querySelector(".scroll");
        const scroll=el("div","scroll");const grid=el("div","grid");
        const start=Date.parse(d.start),end=Date.parse(d.end),duration=end-start;
        const tick=Math.max(0.5, this.config.hours>6?1:0.5)*HOUR;
        grid.style.setProperty("--timeline-width",Math.max(620,this.config.hours*210)+"px");
        grid.style.setProperty("--tick-width",tick/duration*100+"%");
        const corner=el("div","sticky timeheader corner","SENDER");const axis=el("div","timeheader axis");
        for(let t=start;t<end;t+=tick){const mark=el("div","tick",fmt.format(t));mark.style.left=(t-start)/duration*100+"%";axis.append(mark);}
        grid.append(corner,axis);
        const now=Date.now();
        for(const row of d.rows) {
          const station=el("div","sticky station");
          if(row.number!==null){station.append(el("span","number",String(row.number)));const tune=btn(row.name,()=>this.tune(row,d));tune.title="Sender "+row.number+" wählen";station.append(tune);}
          else station.append(el("span","label",row.name));
          station.title=row.name+" · XMLTV-ID: "+row.id;
          const lane=el("div","lane");
          for(const p of row.programmes) {
            const a=Date.parse(p.start),b=Date.parse(p.stop);
            if(!Number.isFinite(a)||!Number.isFinite(b)||b<=a)continue;
            const left=(Math.max(a,start)-start)/duration*100;const width=(Math.min(b,end)-Math.max(a,start))/duration*100;
            if(width<=0)continue;
            const running=a<=now&&now<b;
            const prog=btn("",()=>this.showDetail(row,p,d),"program"+(running?" running":""));
            prog.style.left=left+"%";prog.style.width="max(0px, calc("+width+"% - 3px))";
            const time=fmt.format(a)+" – "+fmt.format(b);
            prog.append(el("span","title",p.title),el("span","time",time));
            prog.title=p.title+" · "+time;prog.ariaLabel=row.name+": "+p.title+" "+time;lane.append(prog);
          }
          if(now>=start&&now<end){const line=el("div","nowline");line.style.left=(now-start)/duration*100+"%";lane.append(line);}
          grid.append(station,lane);
        }
        scroll.append(grid);this.area.replaceChildren(scroll);
        if(oldScroll){scroll.scrollLeft=oldScroll.scrollLeft;scroll.scrollTop=oldScroll.scrollTop;}
      }
      const prev=btn("‹ Sender",()=>{this.offset=Math.max(0,this.offset-this.config.rows);this.refresh();});prev.disabled=d.offset<=0;
      const next=btn("Sender ›",()=>{this.offset+=this.config.rows;this.refresh();});next.disabled=d.offset+d.rows.length>=d.total;
      const info=el("span","",d.total? (d.offset+1)+"–"+(d.offset+d.rows.length)+" von "+d.total : "0 Sender");
      this.footer.replaceChildren(prev,info,next);
    }
    showDetail(row,p,d) {
      const detail=el("div","detail");detail.append(btn("Schließen",()=>this.detailArea.replaceChildren(),"close"));
      detail.append(el("h3","",p.title),el("div","meta",row.name+" · "+dateFmt.format(Date.parse(p.start))+" · "+fmt.format(Date.parse(p.start))+" – "+fmt.format(Date.parse(p.stop))+(p.category?" · "+p.category:"")));
      if(p.description)detail.append(el("p","",p.description));
      if(row.number!==null)detail.append(btn("Zu Sender "+row.number+" wechseln",()=>this.tune(row,d),"primary"));
      else detail.append(el("p","meta","XMLTV-ID: "+row.id+" · Sendernummer noch nicht zugeordnet."));
      this.detailArea.replaceChildren(detail);
    }
    async tune(row,d) {
      if(row.number===null)return;
      try {
        await this._hass.callService(DOMAIN,"tune",{number:row.number,entry_id:d.entry_id});
        this.notice.textContent="Sender "+row.number+" angefordert. Die Box bestätigt den Wechsel nicht.";
      } catch(e){this.notice.textContent="Senderwechsel fehlgeschlagen: "+(e.message||"Fernbedienung prüfen.");}
    }
  }
  customElements.define(TAG,MagentaEPGCard);
  window.customCards=window.customCards||[];
  if(!window.customCards.some(card=>card.type===TAG))window.customCards.push({type:TAG,name:"MagentaTV EPG",description:"Interaktives TV-Programm mit Senderzeilen und Zeitachse",preview:false});
})();
