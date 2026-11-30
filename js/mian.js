
function videoChange(){			
		$('.videos').each(function () {
				$(this).html("<div class='play'></div>");					
		});
}
videoChange();
function setYoutube(isyutube){
	if(isyutube==1){
		$('[id=VideoYoutube]').each(function(){
		$(this).attr('checked','true');
		});            
	}else if(isyutube==3){
		$('[id=VideoPolyv]').each(function(){
			$(this).attr('checked','true');
			});					
	}else{
		$('[id=VideoYouku]').each(function(){
		$(this).attr('checked','true');
		});
	}
	videoChange();
}			


if (lang == "zh" )	{
	windowisCh = true;			
}else {
	windowisCh = false;
}			
				
    	
$(function(){
	$('.videos').each(function () {
		
	var bkIm = this.getAttribute("cover"); 
	var YuID = this.getAttribute("YuID");
	var PoID = this.getAttribute("PoID"); 
	var kuID = this.getAttribute("kuID");     
	this.style.backgroundImage = "url("+bkIm+")";
	var size = this.style.width +" "+ this.style.height;
	this.style.backgroundSize = size;
	this.style.filter = "progid:DXImageTransform.Microsoft.AlphaImageLoader(src="+bkIm+",sizingMethod='scale')";       
																	
	this.onclick = function() {
		// Create an iFrame with autoplay set to true
		
					
		var isPolyv = document.getElementById("VideoPolyv");

		if(isPolyv && isPolyv.checked){

			var divNew = document.createElement("div");
			divNew.setAttribute("id",YuID);
			this.innerHTML="";
			this.appendChild(divNew);			
			var player = polyvPlayer({
				wrap: '#'+YuID,
				width: this.style.width,
				height: this.style.height,
				vid: PoID,
				});

		}else{
			var iframe = document.createElement("iframe");
			var whichVideo = document.getElementById("VideoYoutube");
		
			if (whichVideo.checked) {
				var iframe_url = "https://www.youtube.com/embed/" + YuID+"?autoplay=1";
			} else {
				var iframe_url = "https://player.youku.com/embed/" + kuID+"?autoplay=1";
			}           
			iframe.setAttribute("src",iframe_url);
			iframe.setAttribute("frameborder",'0');
			iframe.setAttribute("allowfullscreen","1");
			iframe.setAttribute("allowtransparency","true");			
			iframe.setAttribute("allow","autoplay");
			iframe.setAttribute("width",this.style.width);
			iframe.setAttribute("height",this.style.height);
			iframe.setAttribute("style","background-color:#FFF;");
			this.innerHTML="";
			this.appendChild(iframe);
		}
	}						 						 						 						 						 			
	});
});
						

$(document).ready(function() {

	$(".imBx").imgbox({
		'speedIn'		: 0,
		'speedOut'		: 0,
		'alignment'		: 'center',
		'overlayShow'	: true,
		'allowMultiple'	: false
	});
});


	      	
$(document).ready(function(){
var obj = $('#indexPeople');
var offset = obj.offset();
var topOffset = offset.top;
var leftOffset = offset.left;
var marginTop = obj.css("marginTop");
var marginLeft = obj.css("marginLeft");

$(window).scroll(function() {
var scrollTop = $(window).scrollTop();

	if (scrollTop +20 >= topOffset){	
		obj.css({'marginTop':marginTop,
						'marginLeft':marginLeft	,
						'position':'relative',
						'top':scrollTop-topOffset+20
						});	
	}

	if (scrollTop +20 < topOffset){
		obj.css({'marginTop':marginTop,
						'marginLeft':marginLeft	,
						'position':'relative',
						'top':0
						});	
	}
});
});	 

		
if(windowisCh){
	$('[id=VideoPolyv]').each(function(){
		$(this).attr('checked','true');
	});

	//$('#VideoYouku').attr('checked','true');
} else {
	//$('#VideoYoutube').attr('checked','true');
	$('[id=VideoYoutube]').each(function(){
		$(this).attr('checked','true');
	});
}	


    				    						