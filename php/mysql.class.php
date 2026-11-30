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
	
	private function env_or_default($name,$default) {
		$value=getenv($name);
		return $value===false ? $default : $value;
	}

	private function local_config() {
		$path=dirname(__FILE__).DIRECTORY_SEPARATOR.'config'.DIRECTORY_SEPARATOR.'database.local.php';
		if(!is_readable($path)) return array();
		$config=include $path;
		return is_array($config) ? $config : array();
	}
	
	function sqltool() {
		$local=$this->local_config();
		$default_host=isset($local['host']) ? $local['host'] : $this->host;
		$default_user=isset($local['user']) ? $local['user'] : $this->user;
		$default_password=isset($local['password']) ? $local['password'] : $this->password;
		$default_db=isset($local['database']) ? $local['database'] : $this->db;
		$host=$this->env_or_default('RFLYSIM_DB_HOST',$default_host);
		$user=$this->env_or_default('RFLYSIM_DB_USER',$default_user);
		$password=$this->env_or_default('RFLYSIM_DB_PASSWORD',$default_password);
		if($password==='__EMPTY__') $password='';
		$db=$this->env_or_default('RFLYSIM_DB_NAME',$default_db);
		$this->conn=mysql_connect($host,$user,$password);
		mysql_select_db($db,$this->conn);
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
     
