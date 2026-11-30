(function(){
  "use strict";

  var CHINESE_NAV_QUERY="(max-width: 960px)";
  var ENGLISH_NAV_QUERY="(max-width: 1160px)";

  function isEnglish(){
    var lang=(document.documentElement.getAttribute("lang")||"").toLowerCase();
    var home=document.getElementById("uiHomeText");
    return lang.indexOf("en")===0||!!(home&&/^home$/i.test(home.textContent.trim()));
  }

  function isRflySimHost(hostname){
    return /(^|\.)rflysim\.(com|cn)$/i.test(hostname||"");
  }

  function initBrandLogos(){
    var useRflySimLogo=isRflySimHost(window.location.hostname);
    var sources=useRflySimLogo?
      ["images/logo4.png?v=20260727_teal1","images/logo2.png","images/logo1.png"]:
      ["images/logo2.png","images/logo1.png"];
    var logos=document.querySelectorAll(".fe-logo img");

    for(var i=0;i<logos.length;i++){
      (function(logo){
        var sourceIndex=0;
        logo.style.visibility="hidden";
        logo.onload=function(){logo.style.visibility="visible";};
        logo.onerror=function(){
          sourceIndex++;
          if(sourceIndex<sources.length){logo.src=sources[sourceIndex];}
          else{
            logo.onerror=null;
            logo.style.visibility="visible";
          }
        };
        logo.alt=useRflySimLogo?"RflySim":"飞行评测 Flight Evaluation";
        if(logo.getAttribute("src")!==sources[0]){logo.src=sources[0];}
        else if(logo.complete){logo.style.visibility="visible";}
      })(logos[i]);
    }
  }

  function initNav(nav,index){
    var menu=nav.querySelector(".fe-menu");
    var toggle=nav.querySelector(".fe-menu-toggle");
    if(!menu||!toggle){return;}

    if(!menu.id){menu.id="siteNavMenu"+(index||"");}
    toggle.setAttribute("aria-controls",menu.id);

    function updateToggleLabel(open){
      var english=isEnglish();
      toggle.setAttribute("aria-label",english?(open?"Close navigation":"Open navigation"):(open?"收起导航":"展开导航"));
      toggle.setAttribute("title",toggle.getAttribute("aria-label"));
    }

    function setOpen(open){
      nav.classList.toggle("is-menu-open",open);
      toggle.setAttribute("aria-expanded",open?"true":"false");
      updateToggleLabel(open);
    }

    var chineseMedia=window.matchMedia(CHINESE_NAV_QUERY);
    var englishMedia=window.matchMedia(ENGLISH_NAV_QUERY);

    function syncLayout(){
      var english=isEnglish();
      var compact=english?englishMedia.matches:chineseMedia.matches;
      nav.setAttribute("data-nav-language",english?"en":"zh");
      nav.classList.toggle("is-compact-nav",compact);
      if(!compact){setOpen(false);}
      else{updateToggleLabel(nav.classList.contains("is-menu-open"));}
    }

    toggle.addEventListener("click",function(){
      setOpen(!nav.classList.contains("is-menu-open"));
    });

    menu.addEventListener("click",function(event){
      var link=event.target.closest("a");
      if(link&&!link.parentElement.classList.contains("lang")){
        setOpen(false);
        window.setTimeout(syncLayout,0);
      }
    });

    document.addEventListener("click",function(event){
      if(nav.classList.contains("is-menu-open")&&!nav.contains(event.target)){setOpen(false);}
    });

    document.addEventListener("keydown",function(event){
      if(event.key==="Escape"&&nav.classList.contains("is-menu-open")){
        setOpen(false);
        toggle.focus();
      }
    });

    function handleViewport(){syncLayout();}
    if(chineseMedia.addEventListener){
      chineseMedia.addEventListener("change",handleViewport);
      englishMedia.addEventListener("change",handleViewport);
    }else if(chineseMedia.addListener){
      chineseMedia.addListener(handleViewport);
      englishMedia.addListener(handleViewport);
    }

    var homeText=document.getElementById("uiHomeText");
    if(homeText&&window.MutationObserver){
      new MutationObserver(syncLayout).observe(homeText,{childList:true,subtree:true,characterData:true});
    }

    setOpen(false);
    syncLayout();
    window.setTimeout(syncLayout,0);
  }

  function init(){
    var navs=document.querySelectorAll(".fe-nav");
    for(var i=0;i<navs.length;i++){initNav(navs[i],i);}
  }

  initBrandLogos();
  if(document.readyState==="loading"){document.addEventListener("DOMContentLoaded",init);}
  else{init();}
})();
