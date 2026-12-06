'use client';
import {useEffect,useRef,type ReactNode} from 'react';
export function Dialog({title,onClose,children}:{title:string;onClose:()=>void;children:ReactNode}){
 const ref=useRef<HTMLDialogElement>(null);
 useEffect(()=>{const previous=document.activeElement as HTMLElement|null;ref.current?.showModal();return()=>{ref.current?.close();(previous?.offsetParent?previous:previous?.closest('details')?.querySelector('summary'))?.focus()}},[]);
 return <dialog ref={ref} className="sat-dialog" aria-label={title} onCancel={e=>{e.preventDefault();onClose()}}><div className="section-title"><h2>{title}</h2><button type="button" className="secondary" aria-label="Close dialog" onClick={onClose}>×</button></div>{children}</dialog>;
}
