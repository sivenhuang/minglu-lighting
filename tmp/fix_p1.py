import glob

OLD = """  var form=document.getElementById('lpForm');
  if(form){
    form.addEventListener('submit',function(){
      if(typeof gtag==='function'){
        gtag('event','generate_lead',{event_category:'form',event_label:LABEL,value:1});
      }
    });
  }"""

NEW = """  var form=document.getElementById('lpForm');
  if(form){
    form.addEventListener('submit',function(e){
      // Validate before send. novalidate disables native checks, so run them here.
      if(!form.checkValidity()){
        e.preventDefault();
        form.reportValidity();
        return;
      }
      if(typeof gtag==='function'){
        gtag('event','generate_lead',{event_category:'form',event_label:LABEL,value:1});
      }
    });
  }"""

n = 0
for f in sorted(glob.glob('lp/*.html')):
    s = open(f, encoding='utf-8').read()
    assert s.count(OLD) == 1, (f, s.count(OLD))
    s = s.replace(OLD, NEW)
    open(f, 'w', encoding='utf-8', newline='\n').write(s)
    n += 1
print('lp forms validated:', n)
