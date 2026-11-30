<?php

error_reporting(E_ALL ^ E_DEPRECATED);

class sqltool{
	private $conn;
//	private $host='localhost';
//	private $user="root";
//	private $password="";
//	private $db="test";
	private $host='127.0.0.1';
	private $user="root";
	private $password="";
	private $db="bdm258386620_db";
	
	
	function sqltool() {
		$this->conn=mysql_connect(getenv('RFLYSIM_PAPER_DB_HOST') ?: $this->host, getenv('RFLYSIM_PAPER_DB_USER') ?: $this->user, getenv('RFLYSIM_PAPER_DB_PASSWORD') ?: $this->password);
		mysql_select_db($this->db,$this->conn);
	    mysql_query("set names utf8");	
	}
   //完成select
   function execute_dql($sql) {
         $res=mysql_query($sql) or die(mysql_error());
		 return $res;
    }
   //完成updates,delete,insert
   function execute_dml($sql) {
	   $b=mysql_query($sql,$this->conn);
	   if(!$b){
		   return 0;//失败
	   }else{
		   if(mysql_affected_rows($this->conn)>0)
			   return 1;
	
		   else return 2;
	   }

   }
   
   function db_close(){
    if(is_object($this->conn)){
    	mysqli_close($this->conn);
    }
   }
}
?>
     
