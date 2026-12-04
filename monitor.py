import tkinter as tk
from tkinter import ttk
import re
import time
import serial
from serial.tools import list_ports

BG='#0b1220'; PANEL='#151f30'; FG='#e6edf6'; MUTED='#91a4bc'; CYAN='#38bdf8'; GREEN='#34d399'
root=tk.Tk(); root.title('Zephyr RTOS | Live Thread Monitor'); root.geometry('1100x720'); root.minsize(850,620); root.configure(bg=BG)
style=ttk.Style(); style.theme_use('clam')
style.configure('Treeview',background=PANEL,fieldbackground=PANEL,foreground=FG,rowheight=34,borderwidth=0,font=('Segoe UI',10))
style.configure('Treeview.Heading',background='#243248',foreground=FG,relief='flat',font=('Segoe UI',10,'bold'))
style.map('Treeview',background=[('selected','#304763')],foreground=[('selected',FG)])
def label(parent,text='',size=11,color=FG,bg=PANEL,bold=False):
    return tk.Label(parent,text=text,bg=bg,fg=color,font=('Segoe UI',size,'bold' if bold else 'normal'),anchor='w')
def panel(parent): return tk.Frame(parent,bg=PANEL,highlightthickness=1,highlightbackground='#26364b')
head=tk.Frame(root,bg=BG); head.pack(fill='x',padx=24,pady=(18,12))
label(head,'ZEPHYR / RTOS',24,FG,BG,True).pack(anchor='w')
label(head,'nRF52832  •  Live thread telemetry  •  UART 115200 baud',11,MUTED,BG).pack(anchor='w')
controls=tk.Frame(root,bg=BG); controls.pack(fill='x',padx=24,pady=(0,12))
port=tk.StringVar(value='COM19'); ports=ttk.Combobox(controls,textvariable=port,values=[p.device for p in list_ports.comports()],width=14); ports.pack(side='left')
ser=None; buffer=b''; last_rx=0; stats={}; current_name=None; last_uptime=None
status=label(controls,'DISCONNECTED',10,MUTED,BG,True); status.pack(side='right')
def disconnect():
    global ser,buffer,last_rx
    if ser is not None: ser.close()
    ser=None; buffer=b''; last_rx=0; status.config(text='DISCONNECTED',fg=MUTED)
def connect():
    global ser,buffer,last_rx,current_name,last_uptime
    disconnect()
    try:
        ser=serial.Serial(port.get().strip(),115200,timeout=0); buffer=b''; last_rx=time.monotonic(); current_name=None; last_uptime=None
        stats.clear(); table.delete(*table.get_children()); uptime.config(text='—'); refresh()
        status.config(text='CONNECTED / waiting for data',fg=GREEN)
    except (serial.SerialException,OSError,ValueError) as e: status.config(text=str(e),fg='#fb7185')
for text,cmd in [('Connect',connect),('Disconnect',disconnect)]:
    tk.Button(controls,text=text,command=cmd,bg='#263b53',fg=FG,activebackground='#36516e',activeforeground=FG,relief='flat',padx=12,pady=4).pack(side='left',padx=5)
metrics=tk.Frame(root,bg=BG); metrics.pack(fill='x',padx=24,pady=(0,12))
for i in range(3): metrics.columnconfigure(i,weight=1,uniform='metric')
def metric(i,title,initial,color):
    p=panel(metrics); p.grid(row=0,column=i,sticky='nsew',padx=(0 if i==0 else 5,0 if i==2 else 5)); label(p,title,10,MUTED,bold=True).pack(anchor='w',padx=15,pady=(10,0)); v=label(p,initial,25,color,bold=True); v.pack(anchor='w',padx=15,pady=(2,12)); return v
uptime=metric(0,'SYSTEM UPTIME','—',FG); busy=metric(1,'CPU BUSY (100 - IDLE)','—',CYAN); idle=metric(2,'CPU IDLE','—',GREEN)
body=tk.Frame(root,bg=BG); body.pack(fill='both',expand=True,padx=24,pady=(0,12)); body.columnconfigure(0,weight=3); body.columnconfigure(1,weight=2); body.rowconfigure(0,weight=1)
left=panel(body); left.grid(row=0,column=0,sticky='nsew',padx=(0,6)); right=panel(body); right.grid(row=0,column=1,sticky='nsew',padx=(6,0))
label(left,'THREAD TELEMETRY',12,bold=True).pack(anchor='w',padx=12,pady=10)
cols=('name','used','total','stack','cpu','cycles'); table=ttk.Treeview(left,columns=cols,show='headings',height=5)
for c,t,w in zip(cols,('Thread','Used B','Total B','Stack %','CPU %','Cycles'),(140,65,65,65,65,90)):
    table.heading(c,text=t); table.column(c,width=w,minwidth=40,anchor='w' if c=='name' else 'center')
table.pack(fill='both',expand=True,padx=10,pady=(0,10))
label(right,'STACK HIGH-WATER MARK',12,bold=True).pack(anchor='w',padx=12,pady=10)
bars=tk.Frame(right,bg=PANEL); bars.pack(fill='both',expand=True,padx=12,pady=(0,8)); bar_widgets={}
label(right,'Peak observed usage / allocated stack',9,MUTED).pack(anchor='w',padx=12,pady=(0,10))
logpanel=panel(root); logpanel.pack(fill='both',expand=True,padx=24,pady=(0,18)); label(logpanel,'RAW UART STREAM',11,bold=True).pack(anchor='w',padx=12,pady=8)
log=tk.Text(logpanel,height=8,bg='#080e19',fg='#a7f3d0',insertbackground=FG,font=('Consolas',10),relief='flat',wrap='none'); log.pack(fill='both',expand=True,padx=10,pady=(0,10))
pattern=re.compile(r'^\s*(\S+)\s*:\s*STACK:\s*unused\s+(\d+)\s+usage\s+(\d+)\s*/\s*(\d+)\s*\((\d+)\s*%\)(?:;\s*CPU:\s*(\d+)\s*%)?')
def refresh():
    for name in list(bar_widgets):
        if name not in stats: bar_widgets.pop(name)[0].destroy()
    for name,(used,total,pct,cpu,cycles) in stats.items():
        values=(name,used,total,f'{pct}%',f'{cpu}%' if cpu is not None else 'N/A',cycles if cycles is not None else '—')
        if table.exists(name): table.item(name,values=values)
        else: table.insert('','end',iid=name,values=values)
        if name not in bar_widgets:
            f=tk.Frame(bars,bg=PANEL); f.pack(fill='x',pady=4); l=label(f); l.pack(fill='x'); track=tk.Frame(f,bg='#29364a',height=8); track.pack(fill='x',pady=3); fill=tk.Frame(track,bg=CYAN); bar_widgets[name]=(f,l,fill)
        _,l,fill=bar_widgets[name]; l.config(text=f'{name}    {used}/{total} B  ({pct}%)'); fill.config(bg='#fb7185' if pct>=85 else CYAN); fill.place(relwidth=max(0,min(1,pct/100)),relheight=1)
    val=stats.get('idle',(0,0,0,None,None))[3]; idle.config(text=f'{val}%' if val is not None else '—'); busy.config(text=f'~{100-val}%' if val is not None else '—')
def update():
    global buffer,last_rx,current_name,last_uptime
    if ser and ser.is_open:
        try:
            data=ser.read(ser.in_waiting)
            if data: last_rx=time.monotonic(); buffer+=data
            changed=False
            while b'\n' in buffer:
                raw,buffer=buffer.split(b'\n',1); line=raw.decode('utf-8',errors='replace').strip(); log.insert('end',line+'\n'); log.see('end')
                m=re.search(r'Uptime:\s*(\d+)',line)
                if m:
                    ms=int(m.group(1))
                    if last_uptime is not None and ms<last_uptime: stats.clear(); table.delete(*table.get_children()); changed=True
                    last_uptime=ms; uptime.config(text=f'{ms/1000:,.1f} s'); current_name=None
                m=pattern.match(line)
                if m:
                    name,unused,used,total,pct,cpu=m.groups(); current_name=name; stats[name]=(int(used),int(total),int(pct),int(cpu) if cpu is not None else None,None); changed=True
                m=re.search(r'Total CPU cycles used:\s*(\d+)',line)
                if m and current_name in stats:
                    stats[current_name]=(*stats[current_name][:4],int(m.group(1))); changed=True
            if len(buffer)>65536: buffer=b''
            if int(log.index('end-1c').split('.')[0])>500: log.delete('1.0','100.0')
            if changed: refresh()
            fresh=time.monotonic()-last_rx<3; status.config(text=f'{"LIVE" if fresh else "NO RECENT DATA"} / {port.get()} / 115200',fg=GREEN if fresh else '#fbbf24')
        except (serial.SerialException,OSError) as e:
            disconnect(); status.config(text=str(e),fg='#fb7185')
    root.after(100,update)
def close(): disconnect(); root.destroy()
root.protocol('WM_DELETE_WINDOW',close); connect(); update(); root.mainloop()
