<?php

require_once "mysql.class.php";
	require("smtp.php"); 
	
//$trans='2,1.5,450,10,25,2;actro,C-7,,,,,,;APC,105x45,,,;Common,max 30A,,;Common,LiPo 5000mAh - 45/60C,3,,,,,,';
$trans1=$_GET["key1"];
$trans2=$_GET["key2"];
$trans3=$_GET["key3"];
$trans4=$_GET["key4"];
$trans5=$_GET["key5"];
$trans6=$_GET["key6"];
$trans7=$_GET["key7"];

$conn=mysql_connect(getenv('RFLYSIM_DB_HOST') ?: '127.0.0.1', getenv('RFLYSIM_DB_USER') ?: 'root', getenv('RFLYSIM_DB_PASSWORD') ?: '');

$iTime=$_SERVER['REQUEST_TIME'];

$iTime=date("Y-m-d H:i:s", $iTime); 
$iIP=$_SERVER['REMOTE_ADDR'];
$iBrwAgent=$_SERVER['HTTP_USER_AGENT'];
$iInput=$trans1;
$iResult=$trans2;

$iResult=preg_replace("/\s/","",$iResult);   

$iFeedback=$trans3;
$iEmail=$trans4;
$iMsg=$trans5;
//$content = file_get_contents("http://api.map.baidu.com/location/ip?ak=snxmq1vQZrTpDuG0u4Qx4sicngj1rpsn&ip={$iIP}&coor=bd09ll");
//$arr=json_decode($content);
$iCalc=$trans6;
if($iIP=="::1"){
	$iLocation="";
}else{
	$json=file_get_contents('http://ip.taobao.com/service/getIpInfo.php?ip='.$iIP);
	$arr=json_decode($json);	
	$iLocation=$arr->data->country."-".$arr->data->area."-".$arr->data->region."-".$arr->data->city."-".$arr->data->isp;
}

$ssql1="insert into usrFeedBack(Time,IP,Location,Email,BrwAgent,Input,Result,Calc,Feedback,Msg) values ('$iTime','$iIP','$iLocation','$iEmail','$iBrwAgent','$iInput','$iResult','$iCalc','$iFeedback','$iMsg')";
$sqltool1=new sqltool();
$sqltool1->execute_dql($ssql1);

$pattern="/^([a-zA-Z0-9]+[_|\_|\.]?)*[a-zA-Z0-9]+@([a-zA-Z0-9]+[_|\_|\.]?)*[a-zA-Z0-9]+\.[a-zA-Z]{2,3}$/";
if(preg_match($pattern,$iEmail)){	
	//使用163邮箱服务器
	$smtpserver = getenv('RFLYSIM_SMTP_HOST');
	//163邮箱服务器端口 
	$smtpserverport = (int) (getenv('RFLYSIM_SMTP_PORT') ?: 25);
	//你的163服务器邮箱账号
	$smtpusermail = getenv('RFLYSIM_SMTP_FROM');
	//收件人邮箱
	$smtpemailto = getenv('RFLYSIM_SMTP_TO');
	//你的邮箱账号(去掉@163.com)
	$smtpuser = getenv('RFLYSIM_SMTP_USER');//SMTP服务器的用户帐号 
	//你的邮箱密码
	$smtppass = getenv('RFLYSIM_SMTP_PASSWORD'); //SMTP服务器的用户密码 
	//邮件主题 
	$mailsubject = $iTime.", ".$iIP.", ".$iLocation;
	//邮件内容 
	//echo $_POST['name'];

	$mailbody=$trans7;
		
	//$mailbody = $_POST['msg'];
	
	//$mailbody = "姓名：".$_POST['name']."\n邮箱：".$_POST['email']."\n公司：".$_POST['company']."\n主题：".$_POST['subject']."\n内容：".$_POST['message'];
	//邮件格式（HTML/TXT）,TXT为文本邮件 
	$mailtype = "TXT";
	//这里面的一个true是表示使用身份验证,否则不使用身份验证. 
	$smtp = new smtp($smtpserver,$smtpserverport,true,$smtpuser,$smtppass);
	//是否显示发送的调试信息 
	$smtp->debug = FALSE;
	//发送邮件
	if ($smtpserver && $smtpuser && $smtppass && $smtpusermail && $smtpemailto) {
		@$smtp->sendmail($smtpemailto, $smtpusermail, $mailsubject, $mailbody, $mailtype);
	}
	
}


?>