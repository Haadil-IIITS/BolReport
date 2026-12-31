import os,base64,requests
from telegram import Update,InlineKeyboardButton,InlineKeyboardMarkup
from telegram.ext import Application,MessageHandler,CommandHandler,CallbackQueryHandler,filters,ContextTypes
API=os.getenv('RAMBLE_API','http://localhost:8001');state={}
async def voice(u:Update,c:ContextTypes.DEFAULT_TYPE):
 f=await u.message.voice.get_file();b=await f.download_as_bytearray();r=requests.post(f'{API}/transcribe',json={'audio_base64':'data:audio/ogg;base64,'+base64.b64encode(b).decode(),'language':'auto'});d=r.json();state[u.effective_chat.id]={'transcript':d.get('transcript','')};await u.message.reply_text('Transcript: '+d.get('transcript','')+'\nSend photo or /report')
async def photo(u:Update,c:ContextTypes.DEFAULT_TYPE):
 f=await u.message.photo[-1].get_file();b=await f.download_as_bytearray();r=requests.post(f'{API}/extract',json={'image_base64':'data:image/jpeg;base64,'+base64.b64encode(b).decode(),'mode':'light'});state.setdefault(u.effective_chat.id,{})['register']=r.json();await u.message.reply_text('Register extracted. /report')
async def report(u:Update,c:ContextTypes.DEFAULT_TYPE):
 s=state.get(u.effective_chat.id,{});r=requests.post(f'{API}/generate-report',json={'worker':'Meena (ASHA)','transcript':s.get('transcript'),'image_base64':None,'language':'auto','mode':'light'});d=r.json();rep=d.get('report',{});txt='\n'.join(f"{k}: {rep.get(k)}" for k in ['person','location','finding','issue','next_step','next_step_when']);txt+='\nFlags: '+', '.join(f['type'] for f in rep.get('red_flags',[]));kb=InlineKeyboardMarkup([[InlineKeyboardButton('Approve',callback_data=f"approved:{d.get('id')}"),InlineKeyboardButton('Reject',callback_data=f"rejected:{d.get('id')}")]]);await u.message.reply_text(txt,reply_markup=kb);state.pop(u.effective_chat.id,None)
async def review(u:Update,c:ContextTypes.DEFAULT_TYPE):
 q=u.callback_query;await q.answer();status,rid=q.data.split(':');requests.post(f'{API}/reports/{rid}/review',json={'status':status});await q.edit_message_text(q.message.text+f'\nStatus: {status}')
def main():
 app=Application.builder().token(os.environ['TELEGRAM_BOT_TOKEN']).build();app.add_handler(MessageHandler(filters.VOICE,voice));app.add_handler(MessageHandler(filters.PHOTO,photo));app.add_handler(CommandHandler('report',report));app.add_handler(CallbackQueryHandler(review));app.run_polling()
if __name__=='__main__':main()
